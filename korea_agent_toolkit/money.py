"""Deterministic parser for Korean currency / number expressions."""
from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation

__all__ = ["parse_korean_money"]

_SINO_DIGITS = {"영": 0, "공": 0, "일": 1, "이": 2, "삼": 3, "사": 4, "오": 5,
                "육": 6, "륙": 6, "칠": 7, "팔": 8, "구": 9}
_SMALL = {"십": 10, "백": 100, "천": 1000}
_BIG = {"만": 10**4, "억": 10**8, "조": 10**12, "경": 10**16}
_BIG_ORDER = ["경", "조", "억", "만"]
_NATIVE = {
    "한": 1, "하나": 1, "두": 2, "둘": 2, "세": 3, "셋": 3, "네": 4, "넷": 4, "다섯": 5,
    "여섯": 6, "일곱": 7, "여덟": 8, "아홉": 9, "열": 10, "스무": 20, "스물": 20,
    "서른": 30, "마흔": 40, "쉰": 50, "예순": 60, "일흔": 70, "여든": 80, "아흔": 90,
}
_APPROX_PREFIX = ["대략", "약", "한"]  # '한' only before digits, handled separately
_RANGE_SUFFIX = ["짜리", "정도", "가량", "안팎", "쯤", "대", "선"]

_TOKEN_RE = re.compile(
    r"(?P<num>\d+(?:\.\d+)?)"
    r"|(?P<native>" + "|".join(sorted(_NATIVE, key=len, reverse=True)) + r")(?=(?:만|억|조|경))"
    r"|(?P<sino>[영공일이삼사오육륙칠팔구십백천만억조경]+)"
    r"|(?P<other>\S)"
)


def _sino_section(s: str) -> tuple[Decimal, list[str]]:
    """Value of a Sino-Korean numeral chunk without big units (e.g. 삼천오백 -> 3500)."""
    total = Decimal(0)
    digit: int | None = None
    warns: list[str] = []
    for ch in s:
        if ch in _SINO_DIGITS:
            if digit is not None:
                warns.append("consecutive Sino-Korean digits")
                total += digit
            digit = _SINO_DIGITS[ch]
        elif ch in _SMALL:
            total += (digit if digit is not None else 1) * _SMALL[ch]
            digit = None
        else:
            warns.append(f"unexpected character '{ch}'")
    if digit is not None:
        total += digit
    return total, warns


def _split_sino(chunk: str) -> list[tuple[str, object]]:
    """Split a Sino-Korean chunk into number/unit tokens."""
    out: list[tuple[str, object]] = []
    buf = ""
    for ch in chunk:
        if ch in _BIG or ch in _SMALL:
            if buf:
                out.append(("num", Decimal(_sino_section(buf)[0])))
                buf = ""
            out.append(("unit", ch))
        else:
            buf += ch
    if buf:
        out.append(("num", _sino_section(buf)[0]))
    return out


def _fmt_krw(n: int) -> str:
    return f"₩{n:,}"


def _breakdown(n: int) -> dict:
    sign = -1 if n < 0 else 1
    n = abs(n)
    res = {
        "gyeong": n // 10**16,
        "jo": (n // 10**12) % 10**4,
        "eok": (n // 10**8) % 10**4,
        "man": (n // 10**4) % 10**4,
        "won": n % 10**4,
    }
    if sign < 0:
        res = {k: -v for k, v in res.items()}
    return res


def _hangul_reading(n: int) -> str:
    if n == 0:
        return "0원"
    sign = "-" if n < 0 else ""
    n = abs(n)
    parts = []
    for name, unit in (("경", 10**16), ("조", 10**12), ("억", 10**8), ("만", 10**4)):
        q, n = divmod(n, unit)
        if q:
            parts.append(f"{q:,}{name}")
    if n:
        parts.append(f"{n:,}")
    return sign + " ".join(parts) + " 원"


def parse_korean_money(text: str) -> dict:
    """Parse a Korean money expression into structured JSON-serialisable dict.

    Returns keys: input, krw, formatted, korean_formatted, unit_breakdown,
    approximate, range_hint, confidence, warnings, ok.
    """
    warnings: list[str] = []
    result = {
        "input": text,
        "ok": False,
        "krw": None,
        "formatted": None,
        "korean_formatted": None,
        "unit_breakdown": None,
        "approximate": False,
        "range_hint": None,
        "confidence": 0.0,
        "warnings": warnings,
    }
    if text is None or not isinstance(text, str) or not text.strip():
        warnings.append("empty input")
        return result

    s = text.strip()
    # normalise full-width digits / symbols and whitespace variants
    s = s.translate(str.maketrans("０１２３４５６７８９．，－", "0123456789.,-"))
    s = s.replace("\u00a0", " ").replace("₩", " ").replace("￦", " ")
    s = re.sub(r"(?i)\bkrw\b", " ", s)
    s = s.replace("원정", "원")
    s = re.sub(r"^\s*금\s*(?=[\d영공일이삼사오육칠팔구십백천만억조])", "", s)

    # Parenthetical notes e.g. (부가세 별도)
    s = re.sub(r"\([^)]*\)", " ", s)

    negative = False
    m = re.match(r"^\s*(?:-|−|마이너스)\s*", s)
    if m:
        negative = True
        s = s[m.end():]

    approximate = False
    for p in ("대략", "약"):
        if s.startswith(p):
            approximate = True
            s = s[len(p):].lstrip()
            break
    else:
        if re.match(r"^한\s*\d", s):
            approximate = True
            s = s[1:].lstrip()

    range_hint = None
    tail = s
    # strip trailing currency marker and punctuation for suffix detection
    tail = re.sub(r"[\s원.]+$", "", tail)
    for suf in _RANGE_SUFFIX:
        if tail.endswith(suf) and len(tail) > len(suf):
            range_hint = suf
            approximate = True
            idx = s.rfind(suf)
            s = s[:idx] + " " + s[idx + len(suf):]
            break
    if re.search(r"(이상|이하|미만|초과)", s):
        mm = re.search(r"(이상|이하|미만|초과)", s)
        range_hint = mm.group(1)
        approximate = True
        s = s.replace(mm.group(1), " ")

    tokens: list[tuple[str, object]] = []
    unknown: list[str] = []
    for mt in _TOKEN_RE.finditer(s):
        if mt.group("num"):
            raw = mt.group("num")
            tokens.append(("num", Decimal(raw)))
        elif mt.group("native"):
            tokens.append(("num", Decimal(_NATIVE[mt.group("native")])))
        elif mt.group("sino"):
            chunk = mt.group("sino")
            # A lone '만' etc. is a unit; digits handled by _split_sino
            tokens.extend(_split_sino(chunk))
        else:
            ch = mt.group("other")
            if ch in ",":
                # thousands separator: only valid between digit tokens; commas were kept in num? handle below
                unknown.append(ch)
            elif ch in "원 whole":
                continue
            else:
                unknown.append(ch)

    # Re-join numbers split by thousands separators: "3" "," "2" -> handled by unknown commas.
    # Simpler: pre-remove commas between digits before tokenising.
    return _finish(text, s, tokens, unknown, negative, approximate, range_hint, result, warnings)


def _retokenize_with_commas(s: str):
    s2 = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", s)
    tokens: list[tuple[str, object]] = []
    unknown: list[str] = []
    for mt in _TOKEN_RE.finditer(s2):
        if mt.group("num"):
            tokens.append(("num", Decimal(mt.group("num"))))
        elif mt.group("native"):
            tokens.append(("num", Decimal(_NATIVE[mt.group("native")])))
        elif mt.group("sino"):
            tokens.extend(_split_sino(mt.group("sino")))
        else:
            ch = mt.group("other")
            if ch == "원":
                continue
            unknown.append(ch)
    return tokens, unknown


def _finish(original, s, _tokens, _unknown, negative, approximate, range_hint, result, warnings):
    tokens, unknown = _retokenize_with_commas(s)
    if unknown:
        warnings.append("ignored unrecognized characters: " + "".join(sorted(set(unknown))))

    if not any(t[0] == "num" or (t[0] == "unit") for t in tokens):
        warnings.append("no numeric expression found")
        return result

    total = Decimal(0)
    section = Decimal(0)   # accumulated within current big-unit group, in base units
    pending: Decimal | None = None
    last_big = None  # value of last big unit applied
    big_seen_stack: list[int] = []
    implicit_man = False
    had_number = False
    group_has_content = False

    i = 0
    n = len(tokens)
    while i < n:
        kind, val = tokens[i]
        if kind == "num":
            if pending is not None:
                warnings.append("consecutive numbers without unit")
                section += pending
            pending = val
            had_number = True
            group_has_content = True
        elif kind == "unit":
            u = val
            if u in _SMALL:
                mult = pending if pending is not None else Decimal(1)
                section += mult * _SMALL[u]
                pending = None
                group_has_content = True
                had_number = True
            else:  # big unit
                bv = _BIG[u]
                if big_seen_stack and bv >= big_seen_stack[-1]:
                    warnings.append("big units out of descending order")
                big_seen_stack.append(bv)
                grp = section + (pending if pending is not None else Decimal(0))
                if not group_has_content and pending is None:
                    grp = Decimal(1)  # e.g. "만원" = 10,000 ; "억" = 100,000,000
                    had_number = True
                total += grp * bv
                section = Decimal(0)
                pending = None
                group_has_content = False
                last_big = bv
        i += 1

    rest = section + (pending if pending is not None else Decimal(0))

    # Implicit 만: "3억 5천" (money) is usually read as 3억 5천만.
    if last_big is not None and last_big >= 10**8 and rest != 0 and section != 0 or (
        last_big is not None and last_big >= 10**8 and pending is not None and section == 0
    ):
        # rest contains a small-unit multiplier (천/백/십) or a bare number right after a big unit
        if section != 0 or (pending is not None and pending < 10):
            implicit_man = True
    if implicit_man:
        total += rest * 10**4
        warnings.append("interpreted trailing number after 억/조 as 만 units (e.g. '3억 5천' = 3억 5천만)")
    else:
        total += rest

    if not had_number:
        warnings.append("no numeric expression found")
        return result

    if total != total.to_integral_value():
        # fractional won, e.g. 0.5원 – round? Keep exact if integral, else round half up and warn
        warnings.append("fractional won rounded to nearest won")
        total = total.quantize(Decimal(1), rounding="ROUND_HALF_UP")

    krw = int(total)
    if negative:
        krw = -krw

    confidence = 1.0
    if unknown:
        confidence -= 0.3
    if implicit_man:
        confidence -= 0.15
    if approximate:
        confidence -= 0.05
    for w in warnings:
        if "consecutive" in w or "order" in w or "rounded" in w:
            confidence -= 0.2
    confidence = max(0.1, round(confidence, 2))

    result.update({
        "ok": True,
        "krw": krw,
        "formatted": _fmt_krw(krw),
        "korean_formatted": _hangul_reading(krw),
        "unit_breakdown": _breakdown(krw),
        "approximate": approximate,
        "range_hint": range_hint,
        "confidence": confidence,
    })
    return result
