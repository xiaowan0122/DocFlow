"""Language detection utility using langdetect."""

from typing import Tuple

# Language code mapping from langdetect codes to our codes
CODE_MAP = {
    "zh-cn": "zh",
    "zh-tw": "zh",
    "ko": "ko",
    "en": "en",
    "ja": "ja",
    "fr": "fr",
    "de": "de",
    "es": "es",
    "ru": "ru",
    "pt": "pt",
    "it": "it",
    "ar": "ar",
    "vi": "vi",
    "th": "th",
}

LANGUAGE_NAMES = {
    "zh": "中文",
    "en": "English",
    "ko": "한국어",
    "ja": "日本語",
    "fr": "Français",
    "de": "Deutsch",
    "es": "Español",
    "ru": "Русский",
    "auto": "自动检测",
}


def detect_language(text: str) -> Tuple[str, float]:
    """
    Detect the language of input text.
    Returns (language_code, confidence).
    """
    if not text or not text.strip():
        return ("en", 0.0)

    try:
        from langdetect import detect_langs
        results = detect_langs(text)
        if results:
            best = results[0]
            code = CODE_MAP.get(best.lang, best.lang)
            return (code, best.prob)
    except Exception:
        pass

    # Fallback: simple CJK character detection
    cjk_count = sum(1 for c in text if '一' <= c <= '鿿' or '㐀' <= c <= '䶿')
    hangul_count = sum(1 for c in text if '가' <= c <= '힯')
    total_chars = len(text.strip())

    if total_chars > 0:
        if cjk_count / total_chars > 0.3:
            return ("zh", 0.6)
        if hangul_count / total_chars > 0.3:
            return ("ko", 0.6)

    return ("en", 0.3)


def get_language_name(code: str) -> str:
    """Get human-readable name for a language code."""
    return LANGUAGE_NAMES.get(code, code)
