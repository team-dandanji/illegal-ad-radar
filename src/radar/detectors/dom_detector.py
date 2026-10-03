"""
DOM 스타일 기반 은닉 기법 탐지 (TRANSPARENT, OFFSCREEN)
"""
from typing import Dict, Any, Optional, Tuple
from .rules import ILLEGAL_KEYWORDS


def is_illegal_text(text: str) -> bool:
    """텍스트 내에 불법 키워드가 포함되어 있는지 확인"""
    if not text:
        return False
    lower_text = text.lower()
    return any(kw.lower() in lower_text for kw in ILLEGAL_KEYWORDS)


def detect_transparent_style(computed_style: Dict[str, Any]) -> bool:
    """
    투명 텍스트 (TRANSPARENT) 여부 검사
    - opacity: 0
    - color: transparent or rgba(..., 0)
    - color == backgroundColor
    """
    opacity_str = str(computed_style.get("opacity", "1")).strip()
    try:
        opacity = float(opacity_str)
        if opacity <= 0.05:
            return True
    except ValueError:
        pass

    color = computed_style.get("color", "").replace(" ", "").lower()
    if color in ["transparent", "rgba(0,0,0,0)", "rgba(255,255,255,0)"]:
        return True

    bg_color = computed_style.get("backgroundColor", "").replace(" ", "").lower()
    if color and bg_color and color == bg_color and color not in ["rgba(0,0,0,0)", "transparent"]:
        return True

    return False


def detect_offscreen_style(computed_style: Dict[str, Any], bounding_box: Optional[Dict[str, float]] = None) -> bool:
    """
    화면 밖 은닉 (OFFSCREEN) 여부 검사
    - font-size: 0~1px
    - position: absolute; left: -9999px 등
    - display: none
    - visibility: hidden
    - text-indent: -9999px
    - width: 0 or height: 0 with overflow: hidden
    """
    # 1. 폰트 크기 극소화
    font_size_str = str(computed_style.get("fontSize", "16px")).lower().replace("px", "").strip()
    try:
        font_size = float(font_size_str)
        if font_size <= 1.0:
            return True
    except ValueError:
        pass

    # 2. display: none / visibility: hidden
    display = computed_style.get("display", "").lower()
    if display == "none":
        return True

    visibility = computed_style.get("visibility", "").lower()
    if visibility == "hidden":
        return True

    # 3. text-indent 극단적 음수
    text_indent_str = str(computed_style.get("textIndent", "0px")).lower().replace("px", "").strip()
    try:
        text_indent = float(text_indent_str)
        if text_indent <= -500:
            return True
    except ValueError:
        pass

    # 4. 좌표 음수 (left, top)
    pos = computed_style.get("position", "").lower()
    if pos in ["absolute", "fixed"]:
        for coord_key in ["left", "top"]:
            val_str = str(computed_style.get(coord_key, "0px")).lower().replace("px", "").strip()
            try:
                val = float(val_str)
                if val <= -500:
                    return True
            except ValueError:
                pass

    # 5. boundingBox 가 화면 밖이거나 크기가 0
    if bounding_box:
        if bounding_box.get("width", 1) <= 1 and bounding_box.get("height", 1) <= 1:
            overflow = computed_style.get("overflow", "").lower()
            if overflow in ["hidden", "clip"]:
                return True
        if bounding_box.get("x", 0) <= -500 or bounding_box.get("y", 0) <= -500:
            return True

    return False
