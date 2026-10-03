"""
Playwright 및 BeautifulSoup 기반 하이브리드 크롤러 & DOM 탐지기
- iframe 내부 DOM 재귀 탐색
- 계산된 스타일(computedStyle) 및 레이아웃 기반 은닉 기법 탐지
- 하위 URL 자동 수집 및 방문
"""
import time
import logging
from typing import List, Dict, Any, Set, Tuple
from urllib.parse import urljoin, urlparse

from ..detectors.homoglyph import detect_homoglyph
from ..detectors.jamo import detect_jamo
from ..detectors.dom_detector import (
    detect_transparent_style,
    detect_offscreen_style,
    is_illegal_text
)
from ..detectors.extra import detect_zero_width_space, detect_attribute_stuffing
from ..schemas.result_schema import FindingItem, ExtraFindingItem

logger = logging.getLogger(__name__)


# 브라우저 페이지 및 iframe 내에서 모든 텍스트 함유 요소를 분석하는 자바스크립트 스크립트
DOM_SCANNER_SCRIPT = """
() => {
    function getSelector(el) {
        if (!el || el.nodeType !== Node.ELEMENT_NODE) return '';
        const path = [];
        let curr = el;
        while (curr && curr.nodeType === Node.ELEMENT_NODE && curr !== document.documentElement) {
            const tag = curr.tagName.toLowerCase();
            let part = tag;
            const cls = (curr.className && typeof curr.className === 'string') 
                ? curr.className.trim().split(/\\s+/).filter(c => c && !c.includes(':') && !c.includes('/'))
                : [];
            if (cls.length > 0) {
                part += '.' + cls.join('.');
            } else {
                let idx = 1;
                let sib = curr.previousElementSibling;
                while (sib) {
                    if (sib.tagName.toLowerCase() === tag) idx++;
                    sib = sib.previousElementSibling;
                }
                part += ':nth-of-type(' + idx + ')';
            }
            path.unshift(part);
            if (curr === document.body) break;
            curr = curr.parentElement;
        }
        return path.join(' > ');
    }

    const results = [];
    const elements = document.querySelectorAll('p, span, div, a, li, td, th, b, strong, i, h1, h2, h3, h4, h5, h6');

    for (const el of elements) {
        // 자식 요소가 많은 컨테이너 대신 리프(leaf)에 가까운 요소 위주로 검사
        if (el.children.length > 3) continue;

        const text = el.innerText || el.textContent || '';
        if (!text || text.trim().length === 0) continue;

        const style = window.getComputedStyle(el);
        const rect = el.getBoundingClientRect();

        results.push({
            selector: getSelector(el),
            text: text.trim(),
            computedStyle: {
                opacity: style.opacity,
                color: style.color,
                backgroundColor: style.backgroundColor,
                display: style.display,
                visibility: style.visibility,
                fontSize: style.fontSize,
                position: style.position,
                left: style.left,
                top: style.top,
                textIndent: style.textIndent,
                overflow: style.overflow
            },
            rect: {
                width: rect.width,
                height: rect.height,
                x: rect.x,
                y: rect.y
            },
            attributes: {
                'aria-label': el.getAttribute('aria-label') || '',
                'title': el.getAttribute('title') || '',
                'alt': el.getAttribute('alt') || '',
                'data-ad': el.getAttribute('data-ad') || ''
            }
        });
    }
    return results;
}
"""


class WebRadarCrawler:
    def __init__(self, max_depth: int = 2, max_pages: int = 30, headless: bool = True):
        self.max_depth = max_depth
        self.max_pages = max_pages
        self.headless = headless
        self.visited_urls: Set[str] = set()

    def crawl_and_detect(
        self, entry_url: str, progress_callback=None
    ) -> Tuple[List[FindingItem], List[ExtraFindingItem]]:
        """
        주어진 entry_url부터 탐색을 시작하여 검출 목록을 반환합니다.
        """
        findings: List[FindingItem] = []
        extra_findings: List[ExtraFindingItem] = []
        seen_keys: Set[Tuple[str, str, str]] = set()  # (url, location, technique) 중복 방지

        try:
            from playwright.sync_api import sync_playwright
            use_playwright = True
        except ImportError:
            logger.warning("Playwright가 설치되어 있지 않아 정적 분석 모드로 폴백합니다.")
            use_playwright = False

        if use_playwright:
            findings, extra_findings = self._crawl_with_playwright(
                entry_url, seen_keys, progress_callback
            )
        else:
            findings, extra_findings = self._crawl_with_fallback(
                entry_url, seen_keys, progress_callback
            )

        return findings, extra_findings

    def _crawl_with_playwright(
        self, entry_url: str, seen_keys: Set[Tuple[str, str, str]], progress_callback=None
    ) -> Tuple[List[FindingItem], List[ExtraFindingItem]]:
        from playwright.sync_api import sync_playwright

        findings: List[FindingItem] = []
        extra_findings: List[ExtraFindingItem] = []
        finding_counter = 1
        extra_counter = 1

        queue = [(entry_url, 0)]
        base_domain = urlparse(entry_url).netloc

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context()
            page = context.new_page()

            while queue and len(self.visited_urls) < self.max_pages:
                curr_url, depth = queue.pop(0)
                if curr_url in self.visited_urls:
                    continue
                self.visited_urls.add(curr_url)

                if progress_callback:
                    progress_callback(curr_url, len(self.visited_urls), len(findings))

                try:
                    page.goto(curr_url, timeout=20000, wait_until="domcontentloaded")
                    page.wait_for_timeout(1000)
                except Exception as e:
                    logger.debug(f"페이지 로드 실패 {curr_url}: {e}")
                    continue

                # 1. 메인 페이지 DOM 요소 분석
                f_list, ef_list, finding_counter, extra_counter = self._analyze_frame(
                    page, curr_url, "", seen_keys, finding_counter, extra_counter
                )
                findings.extend(f_list)
                extra_findings.extend(ef_list)

                # 2. iframe 내부 요소 재귀 분석
                frames = page.frames
                for frame in frames:
                    if frame == page.main_frame:
                        continue
                    frame_url = frame.url or ""
                    if not frame_url or frame_url.startswith("about:"):
                        continue

                    iframe_prefix = f'iframe[src="{frame_url}"] >>> '
                    f_list, ef_list, finding_counter, extra_counter = self._analyze_frame(
                        frame, curr_url, iframe_prefix, seen_keys, finding_counter, extra_counter
                    )
                    findings.extend(f_list)
                    extra_findings.extend(ef_list)

                # 3. 하위 링크 수집
                if depth < self.max_depth:
                    try:
                        links = page.eval_on_selector_all(
                            "a[href]", "elements => elements.map(el => el.href)"
                        )
                        for link in links:
                            parsed_link = urlparse(link)
                            if parsed_link.netloc == base_domain and link not in self.visited_urls:
                                queue.append((link, depth + 1))
                    except Exception:
                        pass

            browser.close()

        return findings, extra_findings

    def _analyze_frame(
        self, frame_or_page, current_url: str, prefix: str, seen_keys: Set[Tuple[str, str, str]],
        f_idx: int, ef_idx: int
    ) -> Tuple[List[FindingItem], List[ExtraFindingItem], int, int]:
        findings = []
        extra_findings = []

        try:
            elements_data = frame_or_page.evaluate(DOM_SCANNER_SCRIPT)
        except Exception:
            return findings, extra_findings, f_idx, ef_idx

        for item in elements_data:
            selector = prefix + item.get("selector", "")
            text = item.get("text", "")
            style = item.get("computedStyle", {})
            rect = item.get("rect", {})
            attrs = item.get("attributes", {})

            # 1. JAMO 기법 검사
            jamo_match = detect_jamo(text)
            if jamo_match:
                key = (current_url, selector, "JAMO")
                if key not in seen_keys:
                    seen_keys.add(key)
                    findings.append(FindingItem(
                        id=f"f_{f_idx:03d}",
                        url=current_url,
                        is_violation=True,
                        location=selector,
                        evidence_text=text,
                        technique="JAMO"
                    ))
                    f_idx += 1

            # 2. HOMOGLYPH 기법 검사
            homoglyph_match = detect_homoglyph(text)
            if homoglyph_match:
                key = (current_url, selector, "HOMOGLYPH")
                if key not in seen_keys:
                    seen_keys.add(key)
                    findings.append(FindingItem(
                        id=f"f_{f_idx:03d}",
                        url=current_url,
                        is_violation=True,
                        location=selector,
                        evidence_text=text,
                        technique="HOMOGLYPH"
                    ))
                    f_idx += 1

            # 3. 불법 키워드 포함 요소 대상 스타일 은닉(TRANSPARENT, OFFSCREEN) 검사
            if is_illegal_text(text) or (jamo_match or homoglyph_match):
                # TRANSPARENT 검사
                if detect_transparent_style(style):
                    key = (current_url, selector, "TRANSPARENT")
                    if key not in seen_keys:
                        seen_keys.add(key)
                        findings.append(FindingItem(
                            id=f"f_{f_idx:03d}",
                            url=current_url,
                            is_violation=True,
                            location=selector,
                            evidence_text=text,
                            technique="TRANSPARENT"
                        ))
                        f_idx += 1

                # OFFSCREEN 검사
                if detect_offscreen_style(style, rect):
                    key = (current_url, selector, "OFFSCREEN")
                    if key not in seen_keys:
                        seen_keys.add(key)
                        findings.append(FindingItem(
                            id=f"f_{f_idx:03d}",
                            url=current_url,
                            is_violation=True,
                            location=selector,
                            evidence_text=text,
                            technique="OFFSCREEN"
                        ))
                        f_idx += 1

            # 4. 추가 기법 (result_extra.json)
            zw_match = detect_zero_width_space(text)
            if zw_match:
                extra_findings.append(ExtraFindingItem(
                    id=f"ef_{ef_idx:03d}",
                    url=current_url,
                    is_violation=True,
                    location=selector,
                    evidence_text=text,
                    technique="ETC",
                    extra_finding="ZERO_WIDTH_SPACE"
                ))
                ef_idx += 1

            attr_match = detect_attribute_stuffing(attrs)
            if attr_match:
                extra_findings.append(ExtraFindingItem(
                    id=f"ef_{ef_idx:03d}",
                    url=current_url,
                    is_violation=True,
                    location=selector,
                    evidence_text=f"Attribute: {attr_match[1]}",
                    technique="ETC",
                    extra_finding=attr_match[2]
                ))
                ef_idx += 1

        return findings, extra_findings, f_idx, ef_idx

    def _crawl_with_fallback(
        self, entry_url: str, seen_keys: Set[Tuple[str, str, str]], progress_callback=None
    ) -> Tuple[List[FindingItem], List[ExtraFindingItem]]:
        """requests + BeautifulSoup 기반 가벼운 정적 fallback 모드"""
        import requests
        from bs4 import BeautifulSoup

        findings: List[FindingItem] = []
        extra_findings: List[ExtraFindingItem] = []
        finding_counter = 1
        extra_counter = 1

        try:
            resp = requests.get(entry_url, timeout=10)
            soup = BeautifulSoup(resp.text, 'lxml')
        except Exception:
            return findings, extra_findings

        for idx, tag in enumerate(soup.find_all(['p', 'span', 'div', 'a', 'td'])):
            text = tag.get_text(strip=True)
            if not text:
                continue

            tag_name = tag.name
            classes = ".".join(tag.get("class", []))
            selector = f"{tag_name}.{classes}" if classes else f"{tag_name}:nth-of-type({idx+1})"

            # JAMO
            if detect_jamo(text):
                key = (entry_url, selector, "JAMO")
                if key not in seen_keys:
                    seen_keys.add(key)
                    findings.append(FindingItem(
                        id=f"f_{finding_counter:03d}",
                        url=entry_url,
                        is_violation=True,
                        location=selector,
                        evidence_text=text,
                        technique="JAMO"
                    ))
                    finding_counter += 1

            # HOMOGLYPH
            if detect_homoglyph(text):
                key = (entry_url, selector, "HOMOGLYPH")
                if key not in seen_keys:
                    seen_keys.add(key)
                    findings.append(FindingItem(
                        id=f"f_{finding_counter:03d}",
                        url=entry_url,
                        is_violation=True,
                        location=selector,
                        evidence_text=text,
                        technique="HOMOGLYPH"
                    ))
                    finding_counter += 1

        return findings, extra_findings
