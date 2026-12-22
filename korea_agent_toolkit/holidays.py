"""Official South Korean public holidays, 2024-2027.

Sources: 관공서의 공휴일에 관한 규정 (incl. 2026 amendment adding 노동절 and 제헌절
as public holidays with substitute holidays), 공휴일에 관한 법률, and the
Korea Astronomy and Space Science Institute calendar for lunar dates.
"""
from __future__ import annotations

import datetime as _dt

__all__ = ["is_korean_holiday", "add_business_days", "list_korean_holidays", "HOLIDAYS", "SUPPORTED_YEARS"]

SUPPORTED_YEARS = (2024, 2025, 2026, 2027)

# date -> (Korean name, English name)
HOLIDAYS: dict[str, tuple[str, str]] = {
    # 2024
    "2024-01-01": ("신정", "New Year's Day"),
    "2024-02-09": ("설날 전날", "Day before Seollal"),
    "2024-02-10": ("설날", "Seollal (Korean New Year)"),
    "2024-02-11": ("설날 다음 날", "Day after Seollal"),
    "2024-02-12": ("대체공휴일(설날)", "Substitute holiday (Seollal)"),
    "2024-03-01": ("삼일절", "Independence Movement Day"),
    "2024-04-10": ("국회의원 선거일", "National Assembly Election Day"),
    "2024-05-05": ("어린이날", "Children's Day"),
    "2024-05-06": ("대체공휴일(어린이날)", "Substitute holiday (Children's Day)"),
    "2024-05-15": ("부처님오신날", "Buddha's Birthday"),
    "2024-06-06": ("현충일", "Memorial Day"),
    "2024-08-15": ("광복절", "Liberation Day"),
    "2024-09-16": ("추석 전날", "Day before Chuseok"),
    "2024-09-17": ("추석", "Chuseok"),
    "2024-09-18": ("추석 다음 날", "Day after Chuseok"),
    "2024-10-01": ("임시공휴일(국군의 날)", "Temporary public holiday (Armed Forces Day)"),
    "2024-10-03": ("개천절", "National Foundation Day"),
    "2024-10-09": ("한글날", "Hangul Day"),
    "2024-12-25": ("기독탄신일", "Christmas Day"),
    # 2025
    "2025-01-01": ("신정", "New Year's Day"),
    "2025-01-27": ("임시공휴일", "Temporary public holiday"),
    "2025-01-28": ("설날 전날", "Day before Seollal"),
    "2025-01-29": ("설날", "Seollal (Korean New Year)"),
    "2025-01-30": ("설날 다음 날", "Day after Seollal"),
    "2025-03-01": ("삼일절", "Independence Movement Day"),
    "2025-03-03": ("대체공휴일(삼일절)", "Substitute holiday (Independence Movement Day)"),
    "2025-05-05": ("어린이날·부처님오신날", "Children's Day / Buddha's Birthday"),
    "2025-05-06": ("대체공휴일(어린이날·부처님오신날)", "Substitute holiday (Children's Day / Buddha's Birthday)"),
    "2025-06-03": ("대통령 선거일", "Presidential Election Day"),
    "2025-06-06": ("현충일", "Memorial Day"),
    "2025-08-15": ("광복절", "Liberation Day"),
    "2025-10-03": ("개천절", "National Foundation Day"),
    "2025-10-05": ("추석 전날", "Day before Chuseok"),
    "2025-10-06": ("추석", "Chuseok"),
    "2025-10-07": ("추석 다음 날", "Day after Chuseok"),
    "2025-10-08": ("대체공휴일(추석)", "Substitute holiday (Chuseok)"),
    "2025-10-09": ("한글날", "Hangul Day"),
    "2025-12-25": ("기독탄신일", "Christmas Day"),
    # 2026
    "2026-01-01": ("신정", "New Year's Day"),
    "2026-02-16": ("설날 전날", "Day before Seollal"),
    "2026-02-17": ("설날", "Seollal (Korean New Year)"),
    "2026-02-18": ("설날 다음 날", "Day after Seollal"),
    "2026-03-01": ("삼일절", "Independence Movement Day"),
    "2026-03-02": ("대체공휴일(삼일절)", "Substitute holiday (Independence Movement Day)"),
    "2026-05-01": ("노동절", "Labor Day"),
    "2026-05-05": ("어린이날", "Children's Day"),
    "2026-05-24": ("부처님오신날", "Buddha's Birthday"),
    "2026-05-25": ("대체공휴일(부처님오신날)", "Substitute holiday (Buddha's Birthday)"),
    "2026-06-03": ("지방선거일", "Local Election Day"),
    "2026-06-06": ("현충일", "Memorial Day"),
    "2026-07-17": ("제헌절", "Constitution Day"),
    "2026-08-15": ("광복절", "Liberation Day"),
    "2026-08-17": ("대체공휴일(광복절)", "Substitute holiday (Liberation Day)"),
    "2026-09-24": ("추석 전날", "Day before Chuseok"),
    "2026-09-25": ("추석", "Chuseok"),
    "2026-09-26": ("추석 다음 날", "Day after Chuseok"),
    "2026-10-03": ("개천절", "National Foundation Day"),
    "2026-10-05": ("대체공휴일(개천절)", "Substitute holiday (National Foundation Day)"),
    "2026-10-09": ("한글날", "Hangul Day"),
    "2026-12-25": ("기독탄신일", "Christmas Day"),
    # 2027
    "2027-01-01": ("신정", "New Year's Day"),
    "2027-02-06": ("설날 전날", "Day before Seollal"),
    "2027-02-07": ("설날", "Seollal (Korean New Year)"),
    "2027-02-08": ("설날 다음 날", "Day after Seollal"),
    "2027-02-09": ("대체공휴일(설날)", "Substitute holiday (Seollal)"),
    "2027-03-01": ("삼일절", "Independence Movement Day"),
    "2027-05-01": ("노동절", "Labor Day"),
    "2027-05-03": ("대체공휴일(노동절)", "Substitute holiday (Labor Day)"),
    "2027-05-05": ("어린이날", "Children's Day"),
    "2027-05-13": ("부처님오신날", "Buddha's Birthday"),
    "2027-06-06": ("현충일", "Memorial Day"),
    "2027-07-17": ("제헌절", "Constitution Day"),
    "2027-07-19": ("대체공휴일(제헌절)", "Substitute holiday (Constitution Day)"),
    "2027-08-15": ("광복절", "Liberation Day"),
    "2027-08-16": ("대체공휴일(광복절)", "Substitute holiday (Liberation Day)"),
    "2027-09-14": ("추석 전날", "Day before Chuseok"),
    "2027-09-15": ("추석", "Chuseok"),
    "2027-09-16": ("추석 다음 날", "Day after Chuseok"),
    "2027-10-03": ("개천절", "National Foundation Day"),
    "2027-10-04": ("대체공휴일(개천절)", "Substitute holiday (National Foundation Day)"),
    "2027-10-09": ("한글날", "Hangul Day"),
    "2027-10-11": ("대체공휴일(한글날)", "Substitute holiday (Hangul Day)"),
    "2027-12-25": ("기독탄신일", "Christmas Day"),
    "2027-12-27": ("대체공휴일(기독탄신일)", "Substitute holiday (Christmas Day)"),
}

_WEEKDAYS_EN = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
_WEEKDAYS_KO = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]


def parse_date(date_str: str) -> _dt.date:
    if isinstance(date_str, _dt.datetime):
        return date_str.date()
    if isinstance(date_str, _dt.date):
        return date_str
    if not isinstance(date_str, str):
        raise ValueError("date must be a string in YYYY-MM-DD format")
    s = date_str.strip()
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%Y.%m.%d", "%Y/%m/%d", "%Y. %m. %d", "%Y. %m. %d."):
        try:
            return _dt.datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    m = None
    import re
    m = re.fullmatch(r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일", s)
    if m:
        try:
            return _dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            pass
    raise ValueError(f"invalid date: {date_str!r} (expected YYYY-MM-DD)")


def _check_year(d: _dt.date) -> None:
    if d.year not in SUPPORTED_YEARS:
        raise ValueError(
            f"year {d.year} is outside the supported range {SUPPORTED_YEARS[0]}-{SUPPORTED_YEARS[-1]}"
        )


def _is_off(d: _dt.date) -> bool:
    return d.weekday() >= 5 or d.isoformat() in HOLIDAYS


def is_korean_holiday(date_str: str) -> dict:
    """Return holiday / weekend / business-day status for a date (2024-2027)."""
    d = parse_date(date_str)
    _check_year(d)
    key = d.isoformat()
    hol = HOLIDAYS.get(key)
    weekend = d.weekday() >= 5
    return {
        "date": key,
        "weekday": _WEEKDAYS_EN[d.weekday()],
        "weekday_ko": _WEEKDAYS_KO[d.weekday()],
        "is_holiday": hol is not None,
        "holiday_name": hol[0] if hol else None,
        "holiday_name_en": hol[1] if hol else None,
        "is_substitute_holiday": bool(hol and hol[0].startswith("대체공휴일")),
        "is_weekend": weekend,
        "is_business_day": not weekend and hol is None,
    }


def add_business_days(date_str: str, days: int) -> dict:
    """Add (or subtract, if negative) N Korean business days, skipping weekends and public holidays.

    The start date itself is never counted. days=0 returns the start date.
    """
    d = parse_date(date_str)
    _check_year(d)
    if isinstance(days, bool) or not isinstance(days, int):
        if isinstance(days, str) and re_int(days):
            days = int(days)
        elif isinstance(days, float) and days.is_integer():
            days = int(days)
        else:
            raise ValueError("days must be an integer")
    if abs(days) > 1000:
        raise ValueError("days must be between -1000 and 1000")
    step = 1 if days >= 0 else -1
    remaining = abs(days)
    cur = d
    skipped: list[str] = []
    while remaining > 0:
        cur = cur + _dt.timedelta(days=step)
        _check_year(cur)
        if _is_off(cur):
            skipped.append(cur.isoformat())
            continue
        remaining -= 1
    return {
        "start_date": d.isoformat(),
        "business_days": days,
        "result_date": cur.isoformat(),
        "result_weekday": _WEEKDAYS_EN[cur.weekday()],
        "skipped_non_business_days": skipped,
    }


def re_int(s: str) -> bool:
    s = s.strip()
    return s.lstrip("+-").isdigit()


def list_korean_holidays(year: int) -> dict:
    year = int(year)
    if year not in SUPPORTED_YEARS:
        raise ValueError(f"year {year} is outside the supported range 2024-2027")
    items = []
    for k in sorted(HOLIDAYS):
        if k.startswith(str(year)):
            d = _dt.date.fromisoformat(k)
            items.append({
                "date": k,
                "weekday": _WEEKDAYS_EN[d.weekday()],
                "name": HOLIDAYS[k][0],
                "name_en": HOLIDAYS[k][1],
                "falls_on_weekend": d.weekday() >= 5,
            })
    return {"year": year, "count": len(items), "holidays": items}
