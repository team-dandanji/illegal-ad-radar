"""
브라우저 안에서 실행하는 DOM 분석 스크립트

PHASE1 : 텍스트/속성을 가진 요소를 수집 (window.__radarEls 에 보관)
PHASE2 : 광고 의심 요소만 CSS 선택자 생성 + 은닉 스타일 분석
         (요소 자신뿐 아니라 상위 요소의 opacity/display/위치 등도 확인)

선택자 규칙 (붙임4)
- 태그명 + 클래스, 상위 요소부터 ' > ' 로 연결
- 같은 태그·클래스 형제가 있으면 :nth-of-type(n) 추가
- 생성한 선택자가 문서에서 정확히 1개 요소만 가리키는지 검사 (2개 이상이면 오답 처리되므로)
"""

HELPERS_JS = r"""
const cssEsc = (s) => (window.CSS && window.CSS.escape)
  ? window.CSS.escape(s)
  : String(s).replace(/[^a-zA-Z0-9_\u00A0-\uFFFF-]/g, (c) => '\\' + c);

const INLINE_TAGS = new Set(['A','ABBR','B','BDI','BDO','BR','CITE','CODE','DATA','DEL','DFN','EM','FONT',
  'I','INS','KBD','LABEL','MARK','Q','S','SAMP','SMALL','SPAN','STRIKE','STRONG','SUB','SUP','TIME','U','VAR','WBR']);

function partFor(el) {
  const tag = el.tagName.toLowerCase();
  if (tag === 'body' || tag === 'html') return tag;
  const cls = Array.from(el.classList).filter((c) => c && c.length <= 64);
  let part = tag + cls.map((c) => '.' + cssEsc(c)).join('');
  const parent = el.parentElement;
  if (parent) {
    const sameTag = Array.from(parent.children).filter((c) => c.tagName === el.tagName);
    if (sameTag.length > 1) {
      const sameSig = sameTag.filter((c) => cls.every((k) => c.classList.contains(k)));
      if (cls.length === 0 || sameSig.length > 1) {
        part += ':nth-of-type(' + (sameTag.indexOf(el) + 1) + ')';
      }
    }
  }
  return part;
}

function cssPath(el) {
  const parts = [];
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) {
    parts.unshift(partFor(e));
    if (e.tagName === 'BODY' || e.tagName === 'HTML') break;
  }
  const doc = el.ownerDocument;
  for (let k = Math.min(2, parts.length); k <= parts.length; k++) {
    const sel = parts.slice(parts.length - k).join(' > ');
    try {
      const m = doc.querySelectorAll(sel);
      if (m.length === 1 && m[0] === el) return sel;
    } catch (e) { /* invalid selector -> try longer */ }
  }
  return parts.join(' > ');
}

function gcs(el) { return el.ownerDocument.defaultView.getComputedStyle(el); }

function parseColor(s) {
  const m = /rgba?\(([^)]+)\)/i.exec(s || '');
  if (!m) return null;
  const p = m[1].split(/[\s,\/]+/).filter(Boolean);
  if (p.length < 3) return null;
  let a = 1;
  if (p.length > 3) a = p[3].endsWith('%') ? parseFloat(p[3]) / 100 : parseFloat(p[3]);
  return { r: parseFloat(p[0]), g: parseFloat(p[1]), b: parseFloat(p[2]), a: isNaN(a) ? 1 : a };
}

function colorDist(a, b) {
  return Math.sqrt((a.r - b.r) ** 2 + (a.g - b.g) ** 2 + (a.b - b.b) ** 2);
}

function chainOf(el) {
  const c = [];
  for (let e = el; e && e.nodeType === 1; e = e.parentElement) c.push(e);
  return c;
}

// 요소에서 위로 올라가며 조건이 연속으로 성립하는 가장 바깥 요소
function topmost(chain, pred) {
  let o = null;
  for (const e of chain) { if (pred(e)) o = e; else break; }
  return o;
}

function effectiveBg(chain) {
  for (const e of chain) {
    const cs = gcs(e);
    if (cs.backgroundImage && cs.backgroundImage !== 'none') return null;  // 배경 이미지면 판단 불가
    const c = parseColor(cs.backgroundColor);
    if (c && c.a >= 0.9) return c;
    if (c && c.a > 0.05) return null;  // 반투명 배경은 판단 불가
  }
  return { r: 255, g: 255, b: 255, a: 1 };
}

function isOutside(e) {
  const win = e.ownerDocument.defaultView;
  const r = e.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) return false;
  const L = r.left + win.scrollX, R = r.right + win.scrollX, B = r.bottom + win.scrollY;
  return R <= 0 || B <= 0 || (L >= 3000 && L >= win.innerWidth * 2);
}

function analyzeHidden(el) {
  const out = [];
  const chain = chainOf(el);
  const push = (technique, origin, reason) => out.push({ technique, origin, reason });
  const cs = gcs(el);

  // ---------- OFFSCREEN (화면 밖 은닉) ----------
  let off = false;
  let dn = null;
  for (const e of chain) if (gcs(e).display === 'none') dn = e;
  if (dn) { push('OFFSCREEN', dn, 'display:none'); off = true; }

  if (!off && (cs.visibility === 'hidden' || cs.visibility === 'collapse')) {
    const o = topmost(chain, (e) => { const v = gcs(e).visibility; return v === 'hidden' || v === 'collapse'; });
    push('OFFSCREEN', o || el, 'visibility:' + cs.visibility); off = true;
  }
  if (!off) {
    const fs = parseFloat(cs.fontSize);
    if (!isNaN(fs) && fs <= 1) {
      const o = topmost(chain, (e) => parseFloat(gcs(e).fontSize) <= 1);
      push('OFFSCREEN', o || el, 'font-size:' + cs.fontSize); off = true;
    }
  }
  if (!off && isOutside(el)) {
    const o = topmost(chain, isOutside) || el;
    const ocs = gcs(o);
    push('OFFSCREEN', o, '화면 밖 배치 (position:' + ocs.position + '; left:' + ocs.left + '; top:' + ocs.top + ')');
    off = true;
  }
  if (!off) {
    const ti = parseFloat(cs.textIndent);
    if (!isNaN(ti) && ti <= -500) {
      const o = topmost(chain, (e) => parseFloat(gcs(e).textIndent) <= -500);
      push('OFFSCREEN', o || el, 'text-indent:' + cs.textIndent); off = true;
    }
  }
  if (!off) {
    for (const e of chain) {
      if (/^matrix\(0, 0, 0, 0,/.test(gcs(e).transform || '')) { push('OFFSCREEN', e, 'transform:scale(0)'); off = true; break; }
    }
  }
  // ---------- 추가 유형: 스크린리더 전용 숨김 (clip / 1px 영역) ----------
  if (!off) {
    for (const e of chain) {
      const ecs = gcs(e);
      const clipped = /rect\(\s*[01]px,?\s*[01]px,?\s*[01]px,?\s*[01]px\s*\)/.test(ecs.clip || '')
        || /inset\(\s*(50|100)%/.test(ecs.clipPath || '')
        || /circle\(\s*0(px|%)?[\s)]/.test(ecs.clipPath || '');
      const r = e.getBoundingClientRect();
      const ov = (ecs.overflow || '') + ' ' + (ecs.overflowX || '') + ' ' + (ecs.overflowY || '');
      const tiny = (r.width <= 1 || r.height <= 1) && /hidden|clip/.test(ov);
      if (clipped || tiny) {
        push('EXTRA_SR_ONLY', e, clipped ? 'clip 영역 0 (스크린리더 전용 숨김)' : '1px 이하 영역 + overflow:hidden');
        break;
      }
    }
  }

  // ---------- TRANSPARENT (투명 텍스트) ----------
  let op = null;
  for (const e of chain) { const v = parseFloat(gcs(e).opacity); if (!isNaN(v) && v <= 0.05) op = e; }
  if (op) {
    push('TRANSPARENT', op, 'opacity:' + gcs(op).opacity);
  } else {
    const c = parseColor(cs.color);
    if (c && c.a <= 0.05) {
      const o = topmost(chain, (e) => { const x = parseColor(gcs(e).color); return !!x && x.a <= 0.05; });
      push('TRANSPARENT', o || el, 'color:' + cs.color);
    } else if (c) {
      const bg = effectiveBg(chain);
      if (bg && colorDist(c, bg) <= 12) {
        const o = topmost(chain, (e) => gcs(e).color === cs.color);
        push('TRANSPARENT', o || el, '글자색(' + cs.color + ')이 배경색(rgb(' + bg.r + ', ' + bg.g + ', ' + bg.b + '))과 같음');
      }
    }
  }
  return out;
}
"""

PHASE1_JS = "() => {\n" + HELPERS_JS + r"""
  const SKIP = new Set(['SCRIPT','STYLE','NOSCRIPT','TEMPLATE','SVG','HEAD','TITLE','META','LINK',
                        'IFRAME','FRAME','OBJECT','EMBED','CANVAS']);
  const els = [];
  window.__radarEls = els;
  const out = [];
  const root = document.body || document.documentElement;
  if (!root) return out;
  const stack = [[root, -1]];
  while (stack.length) {
    const [el, p] = stack.pop();
    if (SKIP.has(el.tagName.toUpperCase())) continue;
    let own = '';
    let hasElemChild = false, allInline = true;
    for (const n of el.childNodes) {
      if (n.nodeType === 3) own += n.nodeValue;
      else if (n.nodeType === 1) { hasElemChild = true; if (!INLINE_TAGS.has(n.tagName.toUpperCase())) allInline = false; }
    }
    const attrs = {};
    for (const a of ['title', 'alt', 'aria-label']) {
      const v = el.getAttribute(a);
      if (v && v.trim().length > 1) attrs[a] = v.slice(0, 500);
    }
    for (const a of el.attributes) {
      if (a.name.startsWith('data-') && a.value && a.value.trim().length > 1 && a.value.length < 500) attrs[a.name] = a.value;
    }
    const hasOwn = own.trim().length > 0;
    let myIdx = p;
    if (hasOwn || Object.keys(attrs).length) {
      myIdx = els.length;
      els.push(el);
      const unit = hasOwn ? ((hasElemChild && allInline) ? el.textContent : own) : '';
      out.push({ i: myIdx, p: p, unit: unit.slice(0, 2000), attrs: attrs });
    }
    const kids = el.children;
    for (let k = kids.length - 1; k >= 0; k--) stack.push([kids[k], myIdx]);
  }
  return out;
}
"""

PHASE2_JS = "(indices) => {\n" + HELPERS_JS + r"""
  const els = window.__radarEls || [];
  const out = {};
  for (const i of indices) {
    const el = els[i];
    if (!el || !el.isConnected) continue;
    let hidden = [];
    try {
      hidden = analyzeHidden(el).map((h) => ({
        technique: h.technique,
        reason: h.reason,
        origin: cssPath(h.origin),
        originText: (h.origin.textContent || '').trim().slice(0, 1000),
      }));
    } catch (e) { hidden = []; }
    out[i] = { selector: cssPath(el), hidden: hidden };
  }
  return out;
}
"""

IFRAME_INFO_JS = "(e) => {\n" + HELPERS_JS + r"""
  const src = e.src || '';
  let same = 0;
  if (src) { for (const f of e.ownerDocument.querySelectorAll('iframe, frame')) if (f.src === src) same++; }
  return { tag: e.tagName.toLowerCase(), src: src, sameSrc: same, path: cssPath(e) };
}
"""

LINKS_JS = r"""
() => {
  const links = new Set();
  // 스크립트 안의 따옴표 문자열 중 페이지 주소로 보이는 것
  //  - 확장자형: 'view.do?id=1', 'view.jsp'
  //  - 경로형  : '/board/view?id=1024', './view?id=1', 'https://...'
  //  - 쿼리형  : 'view?id=1024'
  const reExt = /['"]([^'"\s]+?\.(?:do|jsp|php|asp|aspx|html?|action)(?:\?[^'"\s]*)?)['"]/gi;
  const rePath = /['"]((?:https?:\/\/|\.{0,2}\/)[^'"\s<>]*|[\w.\-\/]+\?[\w.\-%]+=[^'"\s<>]*)['"]/gi;
  const addFromScript = (s) => {
    for (const re of [reExt, rePath]) {
      re.lastIndex = 0;
      let m;
      while ((m = re.exec(s)) !== null) {
        const u = m[1];
        if (!u || u === '/' || u.startsWith('//')) continue;
        try { links.add(new URL(u, location.href).href); } catch (e) {}
      }
    }
  };
  for (const a of document.querySelectorAll('a[href], area[href]')) {
    const raw = a.getAttribute('href') || '';
    if (/^\s*javascript:/i.test(raw)) { addFromScript(raw); continue; }  // href="javascript:goView('/board/view?id=1')"
    if (a.href) links.add(a.href);
  }
  // onclick="location.href='/board/view?id=1'" / goView('view.jsp?...') 형태의 게시판 링크
  for (const el of document.querySelectorAll('[onclick]')) addFromScript(el.getAttribute('onclick') || '');
  const iframes = [];
  for (const f of document.querySelectorAll('iframe[src], frame[src]')) { if (f.src) iframes.push(f.src); }
  return { links: Array.from(links), iframes: iframes };
}
"""

SCROLL_JS = r"""
async () => {
  const h = document.body ? document.body.scrollHeight : 0;
  window.scrollTo(0, h);
  await new Promise((r) => setTimeout(r, 200));
  window.scrollTo(0, 0);
}
"""
