"""Parser for Korean real-estate lease expressions (전세 / 월세 / 반전세)."""
from __future__ import annotations

import re

from .money import parse_korean_money

__all__ = ["parse_korean_rent"]

MAN = 10_000

_UNIT_RE = re.compile(r"[만억조천백십원]|[영공일이삼사오육칠팔구]")
_NUM_TOKEN = r"(?:\d[\d,]*(?:\.\d+)?\s*(?:억|천만|백만|만|천)?\s*(?:\d[\d,]*(?:\.\d+)?\s*(?:백만|만|천)?\s*)*(?:원)?)"


def _has_unit(tok: str) -> bool:
    return bool(_UNIT_RE.search(tok))


def _amount(tok: str, warnings: list[str], role: str) -> int | None:
    """Convert a token to KRW. Bare numbers in lease shorthand are in 만원 units."""
    tok = tok.strip()
    if not tok:
        return None
    # '1억 2,000' / '1억5000' in listings = 1억 + 2,000만
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*억\s*([\d,]+)", tok)
    if m:
        warnings.append(f"{role} '{tok}': trailing number after 억 read as 만원 units")
        return int(float(m.group(1)) * 10**8) + int(m.group(2).replace(",", "")) * MAN
    # '5천' / '삼천' alone in listings = 5천만
    m = re.fullmatch(r"(\d+|[일이삼사오육칠팔구])\s*천", tok)
    if m:
        n = int(m.group(1)) if m.group(1).isdigit() else "일이삼사오육칠팔구".index(m.group(1)) + 1
        warnings.append(f"{role} '{tok}' read as {n}천만 (listing shorthand)")
        return n * 1000 * MAN
    r = parse_korean_money(tok)
    if not r["ok"]:
        warnings.append(f"could not parse {role} amount '{tok}'")
        return None
    v = r["krw"]
    if _has_unit(tok):
        return v
    # bare number: Korean listing shorthand is in units of 10,000 KRW
    if v >= 100_000:
        warnings.append(f"{role} '{tok}' looks like a full KRW amount; interpreted literally")
        return v
    warnings.append(f"{role} '{tok}' has no unit; interpreted as 만원 units (x10,000)")
    return v * MAN


def parse_korean_rent(text: str) -> dict:
    warnings: list[str] = []
    out = {
        "input": text,
        "ok": False,
        "lease_type": None,
        "deposit_krw": None,
        "monthly_rent_krw": None,
        "maintenance_fee_krw": None,
        "confidence": 0.0,
        "warnings": warnings,
    }
    if not isinstance(text, str) or not text.strip():
        warnings.append("empty input")
        return out

    s = text.strip()
    s = s.translate(str.maketrans("０１２３４５６７８９／", "0123456789/"))
    s = s.replace("／", "/")
    lease = None
    if "반전세" in s:
        lease = "banjeonse"
    elif "전세" in s:
        lease = "jeonse"
    elif "월세" in s:
        lease = "wolse"
    elif "단기" in s:
        lease = "short_term"

    # maintenance fee
    maint = None
    maint_found = False
    mm = re.search(r"(관리비|관리)\s*(?:는|은|:)?\s*(없음|별도|포함|무료|無)?\s*(" + _NUM_TOKEN + r")?", s)
    if mm and (mm.group(2) or (mm.group(3) and mm.group(3).strip())):
        maint_found = True
        if mm.group(2) in ("없음", "무료", "포함", "無"):
            maint = 0
            if mm.group(2) == "포함":
                warnings.append("maintenance fee included; reported as 0")
        elif mm.group(2) == "별도":
            maint = None
            warnings.append("maintenance fee listed as 별도 (separate/unspecified)")
        else:
            maint = _amount(mm.group(3), warnings, "maintenance fee")
        s = s[: mm.start()] + " " + s[mm.end():]
    elif re.search(r"관리비\s*(없음|별도)", s):
        pass

    body = re.sub(r"(반전세|전세|월세|보증금|보증|임대|매물|단기임대|단기)", " ", s)
    body = body.replace(":", " ").strip()

    deposit = None
    monthly = None

    # explicit labels: 보증금 X / 월세 Y already stripped labels; look for separators
    sep = None
    for cand in ("/", "에"):
        if cand in body:
            sep = cand
            break
    if sep:
        left, right = body.split(sep, 1)
        left = left.strip()
        right = right.strip()
        # right may contain trailing words
        lt = re.match(r"\s*(" + _NUM_TOKEN + r")", left)
        rt = re.match(r"\s*(" + _NUM_TOKEN + r")", right)
        if lt and lt.group(1).strip():
            deposit = _amount(lt.group(1), warnings, "deposit")
        if rt and rt.group(1).strip():
            monthly = _amount(rt.group(1), warnings, "monthly rent")
        if deposit is None and monthly is None:
            warnings.append("separator found but no amounts parsed")
        if rt and not maint_found:
            rest = right[rt.end():]
            m2 = re.match(r"\s*/\s*(" + _NUM_TOKEN + r")", rest)
            if m2 and m2.group(1).strip():
                maint = _amount(m2.group(1), warnings, "maintenance fee")
    else:
        nums = re.findall(_NUM_TOKEN, body)
        nums = [x for x in nums if x.strip() and re.search(r"\d|[영공일이삼사오육칠팔구]", x)]
        if len(nums) == 1:
            deposit = _amount(nums[0], warnings, "deposit")
            if lease in (None, "jeonse"):
                monthly = 0
        elif len(nums) >= 2:
            deposit = _amount(nums[0], warnings, "deposit")
            monthly = _amount(nums[1], warnings, "monthly rent")
            if len(nums) > 2 and not maint_found:
                maint = _amount(nums[2], warnings, "maintenance fee")
                warnings.append("third amount interpreted as maintenance fee")
        else:
            warnings.append("no amounts found")

    if lease is None:
        if monthly and monthly > 0:
            lease = "wolse"
        elif deposit is not None and (monthly == 0 or monthly is None):
            lease = "jeonse"
            if monthly is None:
                monthly = 0
    if lease == "jeonse" and monthly is None:
        monthly = 0
    if lease == "jeonse" and monthly:
        warnings.append("jeonse listing includes a monthly rent")

    ok = deposit is not None
    conf = 0.0
    if ok:
        conf = 1.0
        assumed = sum(1 for w in warnings if "만원 units" in w)
        conf -= 0.05 * assumed
        if any("could not parse" in w for w in warnings):
            conf -= 0.3
        conf = round(max(0.1, conf), 2)
    out.update({
        "ok": ok,
        "lease_type": lease,
        "deposit_krw": deposit,
        "monthly_rent_krw": monthly,
        "maintenance_fee_krw": maint,
        "confidence": conf,
    })
    return out
