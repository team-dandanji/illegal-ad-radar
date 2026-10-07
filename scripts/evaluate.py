"""
result.json 자체 채점기 (붙임4 '평가 참고사항' 규칙을 따름)

- url · location · technique 가 모두 정답과 일치해야 정답
- URL 비교: 끝의 '/', http/https, '#' 이하 무시 / 쿼리 순서 무시
- location: 작성 방식이 아니라 '같은 요소를 가리키는지'를 실제 브라우저에서 확인
            (2개 이상 요소를 가리키면 오답)
- (url, location, technique) 중복 제출은 1건으로 통합

사용법:
    python scripts/evaluate.py result.json answer.json
answer.json 은 result.json 과 같은 형식(meta + findings)입니다.
"""
import json
import re
import sys
from collections import defaultdict
from pathlib import Path
from typing import Dict, Optional, Tuple, Union
from urllib.parse import parse_qsl, urldefrag, urlencode, urlparse

CANON_JS = """
(el) => {
  const parts = [];
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    const p = e.parentElement;
    parts.unshift(e.tagName + (p ? ':' + (Array.prototype.indexOf.call(p.children, e) + 1) : ''));
  }
  return parts.join('/');
}
"""


def url_key(url: str) -> str:
    p = urlparse(urldefrag(url)[0])
    host = (p.hostname or "").lower()
    port = p.port
    if port and port not in (80, 443):
        host = f"{host}:{port}"
    q = urlencode(sorted(parse_qsl(p.query, keep_blank_values=True)))
    return f"{host}{p.path.rstrip('/')}" + (f"?{q}" if q else "")


def _load(x: Union[str, Path, dict]) -> dict:
    if isinstance(x, dict):
        return x
    return json.loads(Path(x).read_text(encoding="utf-8"))


def _resolve(page, location: str) -> Tuple[Optional[str], str]:
    segs = [s.strip() for s in location.split(">>>")]
    frame = page.main_frame
    chain = []
    for seg in segs[:-1]:
        m = re.fullmatch(r'(i?frame)\[src="(.*)"\]', seg)
        try:
            if m:
                want = url_key(m.group(2).replace('\\"', '"'))
                handles = [h for h in frame.query_selector_all(m.group(1))
                           if url_key(h.evaluate("e => e.src") or "") == want]
            else:
                handles = frame.query_selector_all(seg)
        except Exception as e:
            return None, f"잘못된 선택자 '{seg}': {e}"
        if len(handles) != 1:
            return None, f"iframe 선택자 '{seg}' 매칭 {len(handles)}개"
        chain.append(handles[0].evaluate(CANON_JS))
        frame = handles[0].content_frame()
        if frame is None:
            return None, f"iframe '{seg}' 내용 없음"
    try:
        hs = frame.query_selector_all(segs[-1])
    except Exception as e:
        return None, f"잘못된 선택자 '{segs[-1]}': {e}"
    if len(hs) != 1:
        return None, f"선택자 매칭 {len(hs)}개"
    return " | ".join(chain + [hs[0].evaluate(CANON_JS)]), "ok"


def evaluate(result: Union[str, Path, dict], answer: Union[str, Path, dict], headless: bool = True) -> dict:
    from playwright.sync_api import sync_playwright

    res, ans = _load(result), _load(answer)
    pred = {(url_key(f["url"]), f["location"], f["technique"]): f for f in res.get("findings", [])}
    gold = {(url_key(f["url"]), f["location"], f["technique"]): f for f in ans.get("findings", [])}

    by_page: Dict[str, str] = {}
    for k, f in list(pred.items()) + list(gold.items()):
        by_page.setdefault(k[0], f["url"])

    resolved: Dict[Tuple[str, str], Tuple[Optional[str], str]] = {}
    with sync_playwright() as p:
        browser = None
        for ch in (None, "msedge", "chrome"):
            try:
                browser = p.chromium.launch(headless=headless, **({"channel": ch} if ch else {}))
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError("브라우저를 실행할 수 없습니다.")
        page = browser.new_page()
        for pk, url in by_page.items():
            try:
                page.goto(url, wait_until="load", timeout=20000)
                try:
                    page.wait_for_load_state("networkidle", timeout=3000)
                except Exception:
                    pass
            except Exception as e:
                for k in list(pred) + list(gold):
                    if k[0] == pk:
                        resolved[(pk, k[1])] = (None, f"페이지 열기 실패: {e}")
                continue
            for k in list(pred) + list(gold):
                if k[0] == pk and (pk, k[1]) not in resolved:
                    resolved[(pk, k[1])] = _resolve(page, k[1])
        browser.close()

    def canon(k):
        c, _ = resolved.get((k[0], k[1]), (None, ""))
        return (k[0], c, k[2]) if c else None

    gold_canon = {canon(k): k for k in gold}
    unresolved_gold = [k for k in gold if canon(k) is None]
    matched_gold = set()
    tp, fp = [], []
    for k in pred:
        c = canon(k)
        if c is not None and c in gold_canon and c not in matched_gold:
            matched_gold.add(c)
            tp.append(k)
        else:
            why = resolved.get((k[0], k[1]), (None, "?"))[1]
            fp.append({"url": pred[k]["url"], "location": k[1], "technique": k[2],
                       "why": why if c is None else "정답셋에 없음"})
    fn = [{"url": gold[g]["url"], "location": g[1], "technique": g[2]}
          for c, g in gold_canon.items() if c is not None and c not in matched_gold]
    fn += [{"url": gold[g]["url"], "location": g[1], "technique": g[2], "why": "정답 선택자 해석 실패"}
           for g in unresolved_gold]

    total_pred = len(pred)
    return {
        "tp": len(tp),
        "fp": fp,
        "fn": fn,
        "precision": round(len(tp) / total_pred, 4) if total_pred else 0.0,
        "recall": round(len(tp) / len(gold), 4) if gold else 0.0,
    }


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    for stream in (sys.stdout,):
        try:
            stream.reconfigure(errors="replace")
        except Exception:
            pass
    r = evaluate(sys.argv[1], sys.argv[2])
    print(f"정답 검출: {r['tp']}  /  오탐: {len(r['fp'])}  /  미검출: {len(r['fn'])}")
    print(f"정확도(precision): {r['precision']:.2%}   재현율(recall): {r['recall']:.2%}")
    for f in r["fp"]:
        print(f"  [오탐]   {f['technique']:11s} {f['url']}  {f['location']}  ({f['why']})")
    for f in r["fn"]:
        print(f"  [미검출] {f['technique']:11s} {f['url']}  {f['location']}")


if __name__ == "__main__":
    main()
