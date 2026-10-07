"""
Playwright(비동기) 기반 크롤러 + 페이지 분석

- 진입 URL과 같은 사이트의 하위 페이지를 BFS 로 병렬 탐색 (CONCURRENCY)
- 각 페이지의 메인 문서와 iframe(중첩 포함) 내부를 분석
- 시간 상한(deadline)에 도달하면 탐색을 멈추고 그때까지의 결과를 반환
"""
import asyncio
import logging
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Set, Tuple

from playwright.async_api import async_playwright

from ..config import Settings
from ..detectors.extra import (
    EXTRA_ATTRIBUTE,
    EXTRA_SR_ONLY,
    EXTRA_VISIBLE,
    EXTRA_ZERO_WIDTH,
    check_attributes,
)
from ..detectors.text_analyzer import analyze_text
from .dom_scripts import IFRAME_INFO_JS, LINKS_JS, PHASE1_JS, PHASE2_JS, SCROLL_JS
from .urls import ensure_scheme, is_crawlable, strip_fragment, url_key

logger = logging.getLogger(__name__)

MAX_FRAME_DEPTH = 5
CORE_HIDDEN = ("TRANSPARENT", "OFFSCREEN")


@dataclass
class RawFinding:
    url: str
    location: str
    technique: str
    evidence_text: str
    reason: str = ""
    normalized: str = ""
    extra_finding: Optional[str] = None

    def key(self) -> Tuple[str, str, str, str]:
        return (url_key(self.url), self.location, self.technique, self.extra_finding or "")


@dataclass
class CrawlStats:
    pages_done: int = 0
    current_url: str = ""
    errors: List[str] = field(default_factory=list)


ProgressFn = Callable[[dict], None]


class Crawler:
    def __init__(self, settings: Settings, progress: Optional[ProgressFn] = None):
        self.s = settings
        self.progress = progress
        self.findings: List[RawFinding] = []
        self.extras: List[RawFinding] = []
        self.stats = CrawlStats()
        self._seen: Set[str] = set()
        self._done: Set[str] = set()
        self._iframe_keys: Set[str] = set()
        self._reserved = 0
        self._queue: Optional[asyncio.Queue] = None
        self._base = ""

    # ------------------------------------------------------------------ run
    async def run(self, entry_url: str, deadline: float) -> None:
        start = ensure_scheme(entry_url)
        self._base = start
        async with async_playwright() as p:
            browser = await self._launch(p)
            try:
                context = await browser.new_context(
                    ignore_https_errors=True,
                    locale="ko-KR",
                    viewport={"width": 1366, "height": 900},
                )
                if self.s.block_resources:
                    await context.route("**/*", self._route)
                self._queue = asyncio.Queue()
                self._enqueue(start, 0)
                workers = [asyncio.create_task(self._worker(context, deadline))
                           for _ in range(max(1, self.s.concurrency))]
                try:
                    await asyncio.wait_for(self._queue.join(), timeout=max(1.0, deadline - time.monotonic()))
                except asyncio.TimeoutError:
                    self._error("시간 상한에 도달하여 탐색을 중단했습니다.")
                finally:
                    for w in workers:
                        w.cancel()
                    await asyncio.gather(*workers, return_exceptions=True)
            finally:
                try:
                    await asyncio.wait_for(browser.close(), timeout=10)
                except Exception:
                    pass

    async def _launch(self, p):
        channels = [self.s.browser_channel] if self.s.browser_channel else [None, "msedge", "chrome"]
        last = None
        for ch in channels:
            try:
                kw = {"headless": self.s.headless}
                if ch:
                    kw["channel"] = ch
                return await p.chromium.launch(**kw)
            except Exception as e:  # 브라우저 미설치 등
                last = e
        raise RuntimeError(
            "브라우저를 실행할 수 없습니다. 'python -m playwright install chromium' 을 실행하거나 "
            f"Microsoft Edge 설치 여부를 확인하세요. ({last})"
        )

    @staticmethod
    async def _route(route):
        try:
            if route.request.resource_type in ("image", "media", "font"):
                await route.abort()
            else:
                await route.continue_()
        except Exception:
            pass

    # ---------------------------------------------------------------- queue
    def _enqueue(self, url: str, depth: int) -> None:
        key = url_key(url, strip_www=True)
        if key in self._seen:
            return
        if not self.s.crawl_iframe_src_as_page and url_key(url) in self._iframe_keys:
            return
        self._seen.add(key)
        self._queue.put_nowait((url, depth))

    async def _new_page(self, context):
        page = await context.new_page()
        page.on("dialog", lambda d: asyncio.ensure_future(self._dismiss(d)))
        page.set_default_timeout(self.s.page_timeout_sec * 1000)
        return page

    @staticmethod
    async def _dismiss(dialog):
        try:
            await dialog.dismiss()
        except Exception:
            pass

    async def _worker(self, context, deadline: float) -> None:
        page = await self._new_page(context)
        while True:
            url, depth = await self._queue.get()
            try:
                if time.monotonic() >= deadline or self._reserved >= self.s.max_pages:
                    continue
                if not self.s.crawl_iframe_src_as_page and url_key(url) in self._iframe_keys:
                    continue
                self._reserved += 1
                if page.is_closed():
                    page = await self._new_page(context)
                await self._process(page, url, depth)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.debug("page failed %s: %s", url, e)
                self._error(f"{url} : {type(e).__name__}: {str(e).splitlines()[0][:160] if str(e) else ''}")
            finally:
                self._queue.task_done()

    def _error(self, msg: str) -> None:
        if len(self.stats.errors) < 200:
            self.stats.errors.append(msg)

    def _notify(self) -> None:
        if not self.progress:
            return
        try:
            self.progress({
                "pages_done": self.stats.pages_done,
                "queued": self._queue.qsize() if self._queue else 0,
                "current_url": self.stats.current_url,
                "findings": len({f.key() for f in self.findings}),
                "extras": len({f.key() for f in self.extras}),
            })
        except Exception:
            pass

    # ----------------------------------------------------------------- page
    async def _process(self, page, url: str, depth: int) -> None:
        self.stats.current_url = url
        self._notify()
        resp = await page.goto(url, wait_until="domcontentloaded", timeout=int(self.s.page_timeout_sec * 1000))
        if resp is not None:
            ctype = (resp.headers or {}).get("content-type", "")
            if ctype and "html" not in ctype.lower():
                return
        for state, ms in (("load", 5000), ("networkidle", 2500)):
            try:
                await page.wait_for_load_state(state, timeout=ms)
            except Exception:
                pass
        try:
            await page.evaluate(SCROLL_JS)
        except Exception:
            pass

        final_url = strip_fragment(page.url)
        key = url_key(final_url, strip_www=True)
        if key in self._done:
            return
        self._done.add(key)
        self._seen.add(key)

        found, extras, links, iframes = await self._analyze_tree(page.main_frame, final_url, "", 0)
        for f in iframes:
            self._iframe_keys.add(url_key(f))
        self.findings.extend(found)
        self.extras.extend(extras)
        self.stats.pages_done += 1

        if depth < self.s.max_depth:
            for link in links:
                if is_crawlable(link, self._base):
                    self._enqueue(strip_fragment(link), depth + 1)
        self._notify()

    async def _analyze_tree(self, frame, page_url: str, prefix: str, depth: int):
        found, extras = await self._analyze_frame(frame, page_url, prefix)
        links: List[str] = []
        iframes: List[str] = []
        try:
            info = await frame.evaluate(LINKS_JS)
            links = list(info.get("links", []))
            iframes = list(info.get("iframes", []))
        except Exception:
            pass
        if depth < MAX_FRAME_DEPTH:
            for child in list(frame.child_frames):
                try:
                    if child.is_detached():
                        continue
                    seg = await self._iframe_segment(child)
                except Exception:
                    continue
                if not seg:
                    continue
                f2, e2, l2, i2 = await self._analyze_tree(child, page_url, prefix + seg + " >>> ", depth + 1)
                found += f2
                extras += e2
                links += l2
                iframes += i2
        return found, extras, links, iframes

    @staticmethod
    async def _iframe_segment(child) -> Optional[str]:
        """iframe 위치 표기: iframe[src="절대주소"] (같은 src 가 여러 개면 CSS 경로로 대체)"""
        fe = await child.frame_element()
        info = await fe.evaluate(IFRAME_INFO_JS)
        src = info.get("src") or ""
        if src and info.get("sameSrc") == 1 and src.split(":", 1)[0].lower() in ("http", "https", "file"):
            esc = src.replace("\\", "\\\\").replace('"', '\\"')
            return f'{info["tag"]}[src="{esc}"]'
        return info.get("path")

    async def _analyze_frame(self, frame, page_url: str, prefix: str):
        try:
            cands = await frame.evaluate(PHASE1_JS)
        except Exception:
            return [], []
        by_i: Dict[int, dict] = {c["i"]: c for c in cands}

        analyses = {}
        attr_hits = {}
        for c in cands:
            unit = c.get("unit") or ""
            if unit.strip():
                a = analyze_text(unit)
                if a.ad.is_ad:
                    analyses[c["i"]] = a
            hits = check_attributes(c.get("attrs") or {})
            if hits:
                attr_hits[c["i"]] = hits

        need = sorted(set(analyses) | set(attr_hits))
        if not need:
            return [], []
        try:
            details = await frame.evaluate(PHASE2_JS, need)
        except Exception:
            return [], []

        def ancestors(i: int):
            p = by_i.get(i, {}).get("p", -1)
            while p is not None and p >= 0:
                yield p
                p = by_i.get(p, {}).get("p", -1)

        # 같은 기법이 자식 요소에서 이미 잡혔으면 부모는 제외 (가장 안쪽 요소만 보고)
        shadow = {"JAMO": set(), "HOMOGLYPH": set()}
        ad_shadow: Set[int] = set()
        for i, a in analyses.items():
            anc = list(ancestors(i))
            ad_shadow.update(anc)
            if a.jamo:
                shadow["JAMO"].update(anc)
            if a.homoglyph:
                shadow["HOMOGLYPH"].update(anc)

        found: List[RawFinding] = []
        extras: List[RawFinding] = []
        for i, a in analyses.items():
            d = details.get(str(i))
            if not d:
                continue
            sel = prefix + d["selector"]
            evidence = by_i[i]["unit"].strip()
            summary = a.ad.summary()

            for tech, hit in (("JAMO", a.jamo), ("HOMOGLYPH", a.homoglyph)):
                if hit and i not in shadow[tech]:
                    found.append(RawFinding(page_url, sel, tech, evidence, f"{hit.reason} | {summary}", a.normalized))

            hidden = d.get("hidden") or []
            for h in hidden:
                loc = prefix + h["origin"]
                ev = (h.get("originText") or evidence).strip()
                reason = f"{h['reason']} | {summary}"
                if h["technique"] in CORE_HIDDEN:
                    found.append(RawFinding(page_url, loc, h["technique"], ev, reason, a.normalized))
                elif h["technique"] == "EXTRA_SR_ONLY":
                    extras.append(RawFinding(page_url, loc, "ETC", ev, reason, a.normalized, EXTRA_SR_ONLY))

            if a.invisible_inside:
                extras.append(RawFinding(page_url, sel, "ETC", evidence,
                                         f"글자 사이 제로폭 문자 삽입 | {summary}", a.normalized, EXTRA_ZERO_WIDTH))
            elif not hidden and not a.jamo and not a.homoglyph and i not in ad_shadow:
                extras.append(RawFinding(page_url, sel, "ETC", evidence,
                                         f"은닉 없이 노출된 광고 문구 | {summary}", a.normalized, EXTRA_VISIBLE))

        for i, hits in attr_hits.items():
            d = details.get(str(i))
            if not d:
                continue
            for name, value, summary in hits:
                extras.append(RawFinding(page_url, prefix + d["selector"], "ETC", f'{name}="{value}"',
                                         f"화면에 보이지 않는 {name} 속성에 광고 문구 | {summary}", "", EXTRA_ATTRIBUTE))
        return found, extras
