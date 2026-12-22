"""Pyeong <-> square-metre conversion using 1 평 = 3.305785 m²."""
from __future__ import annotations

__all__ = ["convert_area", "PYEONG_IN_SQM"]

PYEONG_IN_SQM = 3.305785

_PYEONG = {"pyeong", "py", "평", "평형"}
_SQM = {"sqm", "m2", "m²", "㎡", "제곱미터", "square_meter", "square_metre", "squaremeters", "sq.m", "sq m"}


def _norm_unit(u: str) -> str:
    if not isinstance(u, str):
        raise ValueError("from_unit must be a string")
    k = u.strip().lower().replace(" ", "")
    if k in _PYEONG or k.replace("형", "") == "평":
        return "pyeong"
    if k in {x.replace(" ", "") for x in _SQM} or k in {"squaremeter", "squaremetre"}:
        return "sqm"
    raise ValueError(f"unsupported unit: {u!r} (use pyeong/평 or sqm/m2/제곱미터)")


def convert_area(value: float, from_unit: str, digits: int = 6) -> dict:
    """Convert an area between pyeong and square metres.

    Returns dict with input_value, from_unit, pyeong, sqm, factor.
    """
    if isinstance(value, str):
        value = float(value.replace(",", "").strip())
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError("value must be a number")
    if value < 0:
        raise ValueError("value must be non-negative")
    unit = _norm_unit(from_unit)
    v = float(value)
    if unit == "pyeong":
        pyeong = v
        sqm = v * PYEONG_IN_SQM
    else:
        sqm = v
        pyeong = v / PYEONG_IN_SQM
    return {
        "input_value": v,
        "from_unit": unit,
        "pyeong": round(pyeong, digits),
        "sqm": round(sqm, digits),
        "factor_pyeong_to_sqm": PYEONG_IN_SQM,
    }
