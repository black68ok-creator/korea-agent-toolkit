"""South Korean Business Registration Number (사업자등록번호) checksum validation."""
from __future__ import annotations

import re

__all__ = ["check_brn_checksum"]

_WEIGHTS = (1, 3, 7, 1, 3, 7, 1, 3, 5)

# Middle two digits encode the tax-office entity classification (broad categories).
def _entity_type(mid: int) -> str:
    if 1 <= mid <= 79:
        return "individual_taxable_general"  # 개인 과세사업자 (일반)
    if mid == 80:
        return "other"
    if 81 <= mid <= 88:
        return "non_profit_or_corporation_hq"  # 영리법인의 본점 등 (81-87), 기타 (88)
    if mid == 89:
        return "non_corporate_religious"
    if 90 <= mid <= 99:
        return "individual_taxable_general"
    return "individual_tax_exempt"  # 00


def brn_check_digit(first9: str) -> int:
    d = [int(c) for c in first9]
    s = sum(d[i] * _WEIGHTS[i] for i in range(9))
    s += (d[8] * 5) // 10
    return (10 - (s % 10)) % 10


def check_brn_checksum(brn: str) -> dict:
    """Validate a Korean business registration number (10 digits)."""
    warnings: list[str] = []
    out = {
        "input": brn,
        "valid": False,
        "normalized": None,
        "digits": None,
        "expected_check_digit": None,
        "entity_type": None,
        "reason": None,
        "warnings": warnings,
    }
    if brn is None:
        out["reason"] = "empty input"
        return out
    s = str(brn).strip()
    s = s.translate(str.maketrans("０１２３４５６７８９", "0123456789"))
    digits = re.sub(r"[\s\-.]", "", s)
    if not digits:
        out["reason"] = "empty input"
        return out
    if not digits.isdigit():
        out["reason"] = "contains non-digit characters"
        return out
    if len(digits) != 10:
        out["reason"] = f"must be 10 digits (got {len(digits)})"
        out["digits"] = digits
        return out
    normalized = f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"
    expected = brn_check_digit(digits[:9])
    valid = expected == int(digits[9])
    out.update({
        "valid": valid,
        "normalized": normalized,
        "digits": digits,
        "expected_check_digit": expected,
        "entity_type": _entity_type(int(digits[3:5])),
        "reason": "checksum valid" if valid else "checksum mismatch",
    })
    if valid:
        warnings.append("checksum validity does not confirm the business is registered or active")
    return out
