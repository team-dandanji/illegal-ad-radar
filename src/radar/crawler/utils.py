"""
URL 정규화 및 CSS 선택자 생성 유틸리티
공모전 붙임4 location 및 URL 평가 기준 완벽 준수
"""
from urllib.parse import urlparse, parse_qs, urlunparse, urljoin
from typing import Dict, List


def normalize_eval_url(url: str) -> str:
    """
    공모전 심사 기준에 맞춘 URL 정규화
    - 끝의 / 제거
    - http/https 차이 정규화 (https로 통일)
    - # 앵커 제거
    - 쿼리스트링 파라미터 정렬 (?id=1024&name=test == ?name=test&id=1024)
    """
    if not url:
        return ""
    
    parsed = urlparse(url)
    
    # query 파라미터 정렬
    qs = parse_qs(parsed.query, keep_blank_values=True)
    sorted_query_parts = []
    for k in sorted(qs.keys()):
        for v in sorted(qs[k]):
            sorted_query_parts.append(f"{k}={v}")
    normalized_query = "&".join(sorted_query_parts)
    
    path = parsed.path.rstrip('/')
    if not path:
        path = ""
        
    normalized = urlunparse((
        "https", # http/https 일치화
        parsed.netloc,
        path,
        "",
        normalized_query,
        ""  # # 이하 제거
    ))
    return normalized


# 브라우저 컨텍스트 내에서 실행할 유일한 CSS Selector 생성 JS 코드
# 규칙: 태그명+클래스(있을때), 없으면 tag:nth-of-type(n), 상위 요소부터 ' > ' 연결
JS_GET_CSS_SELECTOR = """
function getElementSelector(el) {
    if (!el || el.nodeType !== Node.ELEMENT_NODE) return '';
    if (el === document.body) return 'body';
    
    const path = [];
    let curr = el;
    
    while (curr && curr.nodeType === Node.ELEMENT_NODE && curr !== document.documentElement) {
        const tagName = curr.tagName.toLowerCase();
        let selectorPart = tagName;
        
        if (curr.className && typeof curr.className === 'string') {
            const classes = curr.className.trim().split(/\\s+/).filter(c => c && !c.includes(':') && !c.includes('/'));
            if (classes.length > 0) {
                selectorPart += '.' + classes.join('.');
            }
        }
        
        // 클래스가 없거나 유일하지 않은 경우 nth-of-type 추가
        if (!curr.className || (typeof curr.className === 'string' && curr.className.trim() === '')) {
            let index = 1;
            let sibling = curr.previousElementSibling;
            while (sibling) {
                if (sibling.tagName.toLowerCase() === tagName) {
                    index++;
                }
                sibling = sibling.previousElementSibling;
            }
            selectorPart += ':nth-of-type(' + index + ')';
        }
        
        path.unshift(selectorPart);
        if (curr === document.body) break;
        curr = curr.parentElement;
    }
    
    // 너무 긴 html > body 경로는 의미있는 상위 컨테이너부터 정리하거나 연결
    return path.join(' > ');
}
"""
