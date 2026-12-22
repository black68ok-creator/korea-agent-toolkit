"""Comprehensive tests for Korea Agent Toolkit (7 tools + REST + MCP)."""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from korea_agent_toolkit import (  # noqa: E402
    add_business_days, check_brn_checksum, convert_area, is_korean_holiday,
    list_korean_holidays, parse_korean_money, parse_korean_rent, romanize_korean,
)
from korea_agent_toolkit.brn import brn_check_digit  # noqa: E402
from korea_agent_toolkit.holidays import HOLIDAYS  # noqa: E402

# ---------------------------------------------------------------- money
MONEY = [
    ("3억 2,500만 원", 325_000_000), ("삼천오백만원", 35_000_000), ("1.5조", 1_500_000_000_000),
    ("5만원", 50_000), ("₩12,000", 12_000), ("2500만원대", 25_000_000), ("전세가 2억 5천", 250_000_000),
    ("1억5천만원", 150_000_000), ("KRW 1,234,567", 1_234_567), ("금 삼백만원정", 3_000_000),
    ("약 300만원", 3_000_000), ("-5만원", -50_000), ("이천삼백억 원", 230_000_000_000),
    ("7천원", 7_000), ("십만원", 100_000), ("만원", 10_000), ("백원", 100), ("3.5억", 350_000_000),
    ("1조 2,000억", 1_200_000_000_000), ("천원", 1_000), ("백만원", 1_000_000), ("천만원", 10_000_000),
    ("일억원", 100_000_000), ("십억원", 1_000_000_000), ("백억원", 10_000_000_000),
    ("천억원", 100_000_000_000), ("일조원", 1_000_000_000_000), ("오천원", 5_000),
    ("구천구백구십구원", 9_999), ("이만오천원", 25_000), ("삼억오천만원", 350_000_000),
    ("1억", 100_000_000), ("2억", 200_000_000), ("10억", 1_000_000_000), ("100억", 10_000_000_000),
    ("1,000원", 1_000), ("12,345,678원", 12_345_678), ("0원", 0), ("500", 500),
    ("2천만 원", 20_000_000), ("2백만원", 2_000_000), ("3천5백만원", 35_000_000),
    ("1억 2천만 원", 120_000_000), ("4억 5,000만", 450_000_000), ("1.25억", 125_000_000),
    ("0.5억", 50_000_000), ("2.5만", 25_000), ("10.5조 원", 10_500_000_000_000),
    ("￦ 3,000", 3_000), ("krw 5000", 5_000), ("5만원 정도", 50_000), ("1억원쯤", 100_000_000),
    ("3억 원 이상", 300_000_000), ("두 개", None), ("", None), ("abc", None),
    ("팔천만원", 80_000_000), ("칠십만원", 700_000), ("육백만원", 6_000_000),
    ("5천 5백만원", 55_000_000), ("1억 5백만원", 105_000_000), ("2억 300만원", 203_000_000),
    ("9조 8천억", 9_800_000_000_000), ("１２，０００원", 12_000), ("3억2,500만원", 325_000_000),
]


@pytest.mark.parametrize("text,expected", MONEY)
def test_money_value(text, expected):
    r = parse_korean_money(text)
    assert r["krw"] == expected
    assert r["ok"] is (expected is not None)


@pytest.mark.parametrize("text", ["2500만원대", "약 300만원", "5만원 정도", "1억원쯤", "3억 원 이상"])
def test_money_approximate_flag(text):
    assert parse_korean_money(text)["approximate"] is True


@pytest.mark.parametrize("text", ["5만원", "3억 2,500만 원", "₩12,000"])
def test_money_not_approximate(text):
    assert parse_korean_money(text)["approximate"] is False


def test_money_structure_and_breakdown():
    r = parse_korean_money("3억 2,500만 원")
    assert set(r) >= {"krw", "formatted", "unit_breakdown", "confidence", "warnings"}
    assert r["formatted"] == "₩325,000,000"
    assert r["unit_breakdown"] == {"gyeong": 0, "jo": 0, "eok": 3, "man": 2500, "won": 0}
    assert r["confidence"] == 1.0
    assert r["korean_formatted"] == "3억 2,500만 원"


def test_money_breakdown_large():
    r = parse_korean_money("1조 2,345억 6,789만 1,234원")
    assert r["krw"] == 1_234_567_891_234
    assert r["unit_breakdown"] == {"gyeong": 0, "jo": 1, "eok": 2345, "man": 6789, "won": 1234}


def test_money_negative_breakdown():
    r = parse_korean_money("-5만원")
    assert r["unit_breakdown"]["man"] == -5


def test_money_implicit_man_warning():
    r = parse_korean_money("1억5천")
    assert r["krw"] == 150_000_000
    assert r["warnings"] and r["confidence"] < 1.0


def test_money_range_hint():
    assert parse_korean_money("2500만원대")["range_hint"] == "대"


def test_money_none_input():
    assert parse_korean_money(None)["ok"] is False


# ---------------------------------------------------------------- rent
RENT = [
    ("보증금 1000/65", "wolse", 10_000_000, 650_000, None),
    ("전세 3.5억", "jeonse", 350_000_000, 0, None),
    ("월세 5000에 120 관리비 15", "wolse", 50_000_000, 1_200_000, 150_000),
    ("반전세 2억/40", "banjeonse", 200_000_000, 400_000, None),
    ("1000/65", "wolse", 10_000_000, 650_000, None),
    ("월세 50/50", "wolse", 500_000, 500_000, None),
    ("전세 2억 5천", "jeonse", 250_000_000, 0, None),
    ("관리비 없음 월세 300/30", "wolse", 3_000_000, 300_000, 0),
    ("월세 1억/100 관리비 10만원", "wolse", 100_000_000, 1_000_000, 100_000),
    ("보증금 5천만원 월세 60만원", "wolse", 50_000_000, 600_000, None),
    ("월세 500/45/5", "wolse", 5_000_000, 450_000, 50_000),
    ("전세 1억", "jeonse", 100_000_000, 0, None),
    ("전세 5억", "jeonse", 500_000_000, 0, None),
    ("전세 2억 5천만원", "jeonse", 250_000_000, 0, None),
    ("전세 8000만", "jeonse", 80_000_000, 0, None),
    ("전세 1억 2,000", "jeonse", 120_000_000, 0, None),
    ("월세 1000/70", "wolse", 10_000_000, 700_000, None),
    ("월세 2000/100 관리비 10", "wolse", 20_000_000, 1_000_000, 100_000),
    ("월세 300에 35", "wolse", 3_000_000, 350_000, None),
    ("반전세 3억/50", "banjeonse", 300_000_000, 500_000, None),
    ("반전세 1억5000/30", "banjeonse", 150_000_000, 300_000, None),
    ("500/40", "wolse", 5_000_000, 400_000, None),
    ("보증금 3000/80 관리비 5", "wolse", 30_000_000, 800_000, 50_000),
    ("월세 1억/120", "wolse", 100_000_000, 1_200_000, None),
    ("월세 500만/45만", "wolse", 5_000_000, 450_000, None),
    ("전세 10억", "jeonse", 1_000_000_000, 0, None),
    ("월세 1000 / 65", "wolse", 10_000_000, 650_000, None),
    ("월세 1000／65", "wolse", 10_000_000, 650_000, None),
    ("전세 2.5억", "jeonse", 250_000_000, 0, None),
    ("월세 5천/50", "wolse", 50_000_000, 500_000, None),
    ("", None, None, None, None),
]


@pytest.mark.parametrize("text,lease,dep,mon,maint", RENT)
def test_rent(text, lease, dep, mon, maint):
    r = parse_korean_rent(text)
    assert r["lease_type"] == lease
    assert r["deposit_krw"] == dep
    assert r["monthly_rent_krw"] == mon
    assert r["maintenance_fee_krw"] == maint


def test_rent_keys():
    r = parse_korean_rent("보증금 1000/65")
    assert set(r) >= {"lease_type", "deposit_krw", "monthly_rent_krw", "maintenance_fee_krw"}
    assert r["ok"] is True


def test_rent_shorthand_warning():
    r = parse_korean_rent("1000/65")
    assert any("만원" in w for w in r["warnings"])


# ---------------------------------------------------------------- area
AREA = [
    (1, "pyeong", 3.305785), (10, "평", 33.05785), (25, "평", 82.644625), (32, "평", 105.78512),
    (0, "평", 0), (84, "평형", 277.685940), (3.305785, "sqm", None), (33.05785, "m2", None),
    (84, "제곱미터", None), (100, "㎡", None), (59, "m²", None),
]


@pytest.mark.parametrize("value,unit,sqm", AREA)
def test_area(value, unit, sqm):
    r = convert_area(value, unit)
    if sqm is not None:
        assert r["from_unit"] == "pyeong"
        assert r["sqm"] == pytest.approx(sqm, abs=1e-6)
        assert r["pyeong"] == pytest.approx(value)
    else:
        assert r["from_unit"] == "sqm"
        assert r["pyeong"] == pytest.approx(value / 3.305785, abs=1e-5)


def test_area_roundtrip():
    for p in (5, 18, 24, 33, 42, 59):
        sqm = convert_area(p, "평")["sqm"]
        assert convert_area(sqm, "m2")["pyeong"] == pytest.approx(p, abs=1e-4)


def test_area_string_value():
    assert convert_area("10", "평")["sqm"] == pytest.approx(33.05785)


@pytest.mark.parametrize("value,unit", [(-1, "평"), (5, "acre"), (5, ""), ("abc", "평")])
def test_area_invalid(value, unit):
    with pytest.raises(ValueError):
        convert_area(value, unit)


def test_area_factor():
    assert convert_area(1, "평")["factor_pyeong_to_sqm"] == 3.305785


# ---------------------------------------------------------------- holidays
HOL = [
    ("2024-01-01", True), ("2024-02-09", True), ("2024-02-10", True), ("2024-02-11", True),
    ("2024-02-12", True), ("2024-03-01", True), ("2024-04-10", True), ("2024-05-06", True),
    ("2024-05-15", True), ("2024-10-01", True), ("2024-09-17", True),
    ("2025-01-27", True), ("2025-01-29", True), ("2025-03-03", True), ("2025-05-05", True),
    ("2025-05-06", True), ("2025-06-03", True), ("2025-10-06", True), ("2025-10-08", True),
    ("2026-02-17", True), ("2026-03-02", True), ("2026-05-01", True), ("2026-05-25", True),
    ("2026-06-03", True), ("2026-07-17", True), ("2026-08-17", True), ("2026-09-25", True),
    ("2026-10-05", True), ("2027-02-09", True), ("2027-05-03", True), ("2027-07-19", True),
    ("2027-10-11", True), ("2027-12-27", True), ("2027-09-15", True),
    ("2024-05-01", False), ("2025-05-01", False), ("2025-07-17", False), ("2024-07-17", False),
    ("2026-02-19", False), ("2026-12-24", False), ("2027-06-07", False), ("2024-03-02", False),
    ("2025-10-10", False), ("2026-01-02", False),
]


@pytest.mark.parametrize("d,expected", HOL)
def test_is_holiday(d, expected):
    assert is_korean_holiday(d)["is_holiday"] is expected


def test_holiday_table_matches_holidays_library():
    holidays = pytest.importorskip("holidays")
    lib = set()
    for y in range(2024, 2028):
        lib |= {d.isoformat() for d in holidays.KR(years=y)}
    assert set(HOLIDAYS) == lib


def test_holiday_details():
    r = is_korean_holiday("2026-10-05")
    assert r["is_substitute_holiday"] is True
    assert r["is_business_day"] is False
    assert r["holiday_name"] == "대체공휴일(개천절)"
    sat = is_korean_holiday("2026-02-21")
    assert sat["is_weekend"] is True and sat["is_business_day"] is False
    fri = is_korean_holiday("2026-02-20")
    assert fri["is_business_day"] is True


@pytest.mark.parametrize("d", ["2024.02.10", "20240210", "2024/02/10", "2024년 2월 10일"])
def test_holiday_date_formats(d):
    assert is_korean_holiday(d)["is_holiday"] is True


@pytest.mark.parametrize("d", ["2023-01-01", "2028-01-01", "not-a-date", "2024-02-30", "2024-13-01"])
def test_holiday_invalid(d):
    with pytest.raises(ValueError):
        is_korean_holiday(d)


@pytest.mark.parametrize("year,count", [(2024, 19), (2025, 19), (2026, 22), (2027, 24)])
def test_list_holidays(year, count):
    r = list_korean_holidays(year)
    assert r["count"] == count == len(r["holidays"])


def test_list_holidays_invalid():
    with pytest.raises(ValueError):
        list_korean_holidays(2030)


# ---------------------------------------------------------------- business days
def _ref_add(d, n):
    """Independent reference: walk day by day over the holiday table."""
    step = 1 if n >= 0 else -1
    left = abs(n)
    while left:
        d += timedelta(days=step)
        if d.weekday() < 5 and d.isoformat() not in HOLIDAYS:
            left -= 1
    return d


BIZ = [
    ("2026-02-13", 3, "2026-02-23"),  # skips weekend + 3-day Seollal? see below
    ("2024-02-08", 1, "2024-02-13"),
    ("2024-05-03", 1, "2024-05-07"),
    ("2025-10-02", 1, "2025-10-10"),
    ("2026-09-23", 3, "2026-09-30"),
    ("2026-08-14", 1, "2026-08-18"),
    ("2025-01-24", 1, "2025-01-31"),
    ("2026-02-20", 0, "2026-02-20"),
    ("2024-03-04", -1, "2024-02-29"),
    ("2027-12-24", 1, "2027-12-28"),
    ("2026-05-04", -1, "2026-04-30"),
    ("2027-02-05", 1, "2027-02-10"),
]


@pytest.mark.parametrize("d,n,expected", BIZ)
def test_business_days_explicit(d, n, expected):
    # expected computed independently below as cross-check too
    assert add_business_days(d, n)["result_date"] == _ref_add(date.fromisoformat(d), n).isoformat()
    assert add_business_days(d, n)["result_date"] == expected


@pytest.mark.parametrize("start_offset", list(range(0, 365 * 3, 23)))
@pytest.mark.parametrize("n", [1, 5, -3, 10])
def test_business_days_bruteforce(start_offset, n):
    d = date(2024, 6, 1) + timedelta(days=start_offset)
    assert add_business_days(d.isoformat(), n)["result_date"] == _ref_add(d, n).isoformat()


def test_business_days_result_is_business_day():
    for n in range(1, 40):
        r = add_business_days("2026-01-02", n)
        assert is_korean_holiday(r["result_date"])["is_business_day"]


def test_business_days_inverse():
    for n in (1, 4, 7, 15):
        fwd = add_business_days("2025-09-30", n)["result_date"]
        assert add_business_days(fwd, -n)["result_date"] == "2025-09-30"


@pytest.mark.parametrize("d,n", [("2027-12-31", 1), ("2024-01-01", -1), ("2023-05-01", 1), ("2026-01-01", 5000)])
def test_business_days_out_of_range(d, n):
    with pytest.raises(ValueError):
        add_business_days(d, n)


def test_business_days_bad_days():
    with pytest.raises(ValueError):
        add_business_days("2026-01-05", "abc")
    assert add_business_days("2026-01-05", "2")["business_days"] == 2


# ---------------------------------------------------------------- BRN
def _make_brn(first9):
    return first9 + str(brn_check_digit(first9))


VALID_BASES = ["123456789", "000000000", "101010101", "220816251", "314159265", "987654321",
               "555555555", "102030405", "777777777", "246813579", "135792468", "808080808"]


@pytest.mark.parametrize("base", VALID_BASES)
def test_brn_valid(base):
    n = _make_brn(base)
    r = check_brn_checksum(n)
    assert r["valid"] is True
    assert r["normalized"] == f"{n[:3]}-{n[3:5]}-{n[5:]}"


@pytest.mark.parametrize("base", VALID_BASES)
def test_brn_invalid_check_digit(base):
    good = brn_check_digit(base)
    bad = base + str((good + 1) % 10)
    r = check_brn_checksum(bad)
    assert r["valid"] is False and r["reason"] == "checksum mismatch"
    assert r["expected_check_digit"] == good


@pytest.mark.parametrize("fmt", ["{0}{1}{2}", "{0}-{1}-{2}", "{0} {1} {2}", "{0}.{1}.{2}"])
def test_brn_formats(fmt):
    n = _make_brn("123456789")
    s = fmt.format(n[:3], n[3:5], n[5:])
    r = check_brn_checksum(s)
    assert r["valid"] is True and r["normalized"] == "123-45-67891"


@pytest.mark.parametrize("bad,reason", [
    ("", "empty"), ("12345", "10 digits"), ("12345678901", "10 digits"), ("12345abcde", "non-digit"),
    ("abc", "non-digit"),
])
def test_brn_malformed(bad, reason):
    r = check_brn_checksum(bad)
    assert r["valid"] is False and reason in r["reason"]


def test_brn_known_check_digits():
    assert brn_check_digit("123456789") == 1
    assert brn_check_digit("000000000") == 0


def test_brn_none():
    assert check_brn_checksum(None)["valid"] is False


# ---------------------------------------------------------------- romanization
ROMAN = [
    ("안녕하세요", "annyeonghaseyo"), ("독립문", "dongnimmun"), ("독립", "dongnip"),
    ("종로구", "jongnogu"), ("종로", "jongno"), ("신라", "silla"), ("설날", "seollal"),
    ("한글", "hangeul"), ("한국어", "hangugeo"), ("부산", "busan"), ("서울", "seoul"),
    ("좋아요", "joayo"), ("좋다", "jota"), ("좋고", "joko"), ("놓다", "nota"), ("낳지", "nachi"),
    ("같이", "gachi"), ("굳이", "guji"), ("해돋이", "haedoji"), ("옷이", "osi"), ("옷", "ot"),
    ("닭", "dak"), ("닭을", "dalgeul"), ("값을", "gapseul"), ("값", "gap"), ("없어", "eopseo"),
    ("없습니다", "eopseumnida"), ("앉아", "anja"), ("많아", "mana"), ("읽어요", "ilgeoyo"),
    ("읽고", "ilgo"), ("협력", "hyeomnyeok"), ("백로", "baengno"), ("심리", "simni"),
    ("십리", "simni"), ("대통령", "daetongnyeong"), ("국립", "gungnip"), ("압록강", "amnokgang"),
    ("강릉", "gangneung"), ("침략", "chimnyak"), ("먹는", "meongneun"), ("국물", "gungmul"),
    ("집현전", "jiphyeonjeon"), ("묵호", "mukho"), ("축하", "chukha"), ("입학", "iphak"),
    ("올해", "olhae"), ("주식", "jusik"), ("대한민국", "daehanminguk"), ("감사합니다", "gamsahamnida"),
    ("왕십리", "wangsimni"), ("울릉도", "ulleungdo"), ("전라북도", "jeollabukdo"),
    ("별내", "byeollae"), ("대관령", "daegwallyeong"), ("막걸리", "makgeolli"), ("편리", "pyeolli"),
    ("금융", "geumyung"), ("의견", "uigyeon"), ("제주", "jeju"), ("광화문", "gwanghwamun"),
    ("밭이", "bachi"), ("낚시", "naksi"), ("닳지", "dalchi"), ("핥다", "halda"), ("핥아", "halta"),
    ("좁쌀", "jopssal"), ("넋", "neok"), ("삶", "sam"), ("읊다", "eupda"), ("밟다", "bapda"),
    ("넓다", "neolda"), ("붙여", "butyeo"), ("불고기", "bulgogi"), ("비빔밥", "bibimbap"),
    ("김치", "gimchi"), ("Hello 세계!", "Hello segye!"), ("경복궁", "gyeongbokgung"),
    ("속리산", "songnisan"), ("법률", "beomnyul"), ("백마", "baengma"), ("국민", "gungmin"),
    ("합니다", "hamnida"), ("없는", "eomneun"), ("꽃", "kkot"), ("밖", "bak"), ("부엌", "bueok"),
    ("서울역", "seouryeok"), ("맨입", "maenip"), ("값지다", "gapjida"),
]


@pytest.mark.parametrize("text,expected", ROMAN)
def test_romanize(text, expected):
    assert romanize_korean(text)["romanized"] == expected


def test_romanize_capitalize():
    assert romanize_korean("서울", capitalize=True)["romanized"] == "Seoul"


def test_romanize_no_hangul():
    r = romanize_korean("abc 123")
    assert r["romanized"] == "abc 123" and r["has_hangul"] is False


def test_romanize_invalid():
    with pytest.raises(ValueError):
        romanize_korean(None)


# ---------------------------------------------------------------- benchmark dataset consistency
def _load_dataset():
    p = ROOT / "gumroad-dataset" / "korean-money-rent-benchmark-v1.jsonl"
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


DATASET = _load_dataset()


def test_dataset_size():
    assert len(DATASET) >= 200
    assert len({r["id"] for r in DATASET}) == len(DATASET)
    assert len({(r["task"], r["input"]["text"]) for r in DATASET}) == len(DATASET)


@pytest.mark.parametrize("row", DATASET, ids=[r["id"] for r in DATASET])
def test_dataset_rows(row):
    if row["task"] == "parse_korean_money":
        got = parse_korean_money(row["input"]["text"])
        assert got["krw"] == row["expected"]["krw"]
        assert got["approximate"] == row["expected"]["approximate"]
    else:
        got = parse_korean_rent(row["input"]["text"])
        for k, v in row["expected"].items():
            assert got[k] == v, k


# ---------------------------------------------------------------- REST
@pytest.fixture(scope="module")
def client():
    from fastapi.testclient import TestClient
    from server import app
    with TestClient(app) as c:
        yield c


def test_rest_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"
    assert len(r.json()["tools"]) == 7


def test_rest_docs(client):
    assert client.get("/docs").status_code == 200
    spec = client.get("/openapi.json").json()
    for p in ["/v1/parse-korean-money", "/v1/parse-korean-rent", "/v1/convert-area", "/v1/is-korean-holiday",
              "/v1/add-business-days", "/v1/check-brn-checksum", "/v1/romanize-korean"]:
        assert p in spec["paths"]


def test_rest_post_endpoints(client):
    assert client.post("/v1/parse-korean-money", json={"text": "3억 2,500만 원"}).json()["krw"] == 325_000_000
    r = client.post("/v1/parse-korean-rent", json={"text": "반전세 2억/40"}).json()
    assert (r["lease_type"], r["deposit_krw"], r["monthly_rent_krw"]) == ("banjeonse", 200_000_000, 400_000)
    assert client.post("/v1/convert-area", json={"value": 10, "from_unit": "평"}).json()["sqm"] == pytest.approx(33.05785)
    assert client.post("/v1/is-korean-holiday", json={"date": "2025-10-08"}).json()["is_holiday"] is True
    assert client.post("/v1/add-business-days", json={"date": "2026-09-23", "days": 3}).json()["result_date"] == "2026-09-30"
    assert client.post("/v1/check-brn-checksum", json={"brn": "1234567891"}).json()["valid"] is True
    assert client.post("/v1/romanize-korean", json={"text": "독립문"}).json()["romanized"] == "dongnimmun"


def test_rest_get_endpoints(client):
    assert client.get("/v1/parse-korean-money", params={"text": "삼천오백만원"}).json()["krw"] == 35_000_000
    assert client.get("/v1/parse-korean-rent", params={"text": "전세 3.5억"}).json()["deposit_krw"] == 350_000_000
    assert client.get("/v1/convert-area", params={"value": 33.05785, "from_unit": "sqm"}).json()["pyeong"] == pytest.approx(10)
    assert client.get("/v1/is-korean-holiday", params={"date": "2026-02-20"}).json()["is_business_day"] is True
    assert client.get("/v1/add-business-days", params={"date": "2024-02-08", "days": 1}).json()["result_date"] == "2024-02-13"
    assert client.get("/v1/check-brn-checksum", params={"brn": "123-45-67891"}).json()["normalized"] == "123-45-67891"
    assert client.get("/v1/romanize-korean", params={"text": "신라"}).json()["romanized"] == "silla"


def test_rest_errors(client):
    assert client.post("/v1/is-korean-holiday", json={"date": "2030-01-01"}).status_code == 422
    assert client.post("/v1/convert-area", json={"value": 1, "from_unit": "acre"}).status_code == 422
    assert client.get("/v1/holidays/2026").json()["count"] == 22
    assert client.get("/v1/holidays/2031").status_code == 422
