"""Generate the Gumroad benchmark dataset (synthetic, deterministic, seed=20261222).

Ground-truth labels are computed from the numeric components used to *construct*
each expression (independent of the parser). Run: python gumroad-dataset/generate_dataset.py
"""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from korea_agent_toolkit import parse_korean_money, parse_korean_rent  # noqa: E402

SINO = "영일이삼사오육칠팔구"


def sino(n: int) -> str:
    """Sino-Korean reading of 1 <= n < 10000."""
    assert 0 < n < 10000
    out = ""
    for unit, name in ((1000, "천"), (100, "백"), (10, "십")):
        q, n = divmod(n, unit)
        if q:
            out += ("" if q == 1 else SINO[q]) + name
    if n:
        out += SINO[n]
    return out


def sino_full(n: int) -> str:
    """Sino-Korean for any positive n using 만/억/조."""
    if n == 0:
        return "영"
    parts = []
    for unit, name in ((10**12, "조"), (10**8, "억"), (10**4, "만")):
        q, n = divmod(n, unit)
        if q:
            parts.append(sino(q) + name)
    if n:
        parts.append(sino(n))
    return "".join(parts)


def arabic_korean(n: int, spaced=True) -> str:
    parts = []
    for unit, name in ((10**12, "조"), (10**8, "억"), (10**4, "만")):
        q, n = divmod(n, unit)
        if q:
            parts.append(f"{q:,}{name}")
    if n:
        parts.append(f"{n:,}")
    return (" " if spaced else "").join(parts)


def rec_money(text, krw, category, approximate=False):
    return {"task": "parse_korean_money", "input": {"text": text},
            "expected": {"krw": krw, "approximate": approximate}, "category": category}


def rec_rent(text, lease, dep, mon, maint, category):
    return {"task": "parse_korean_rent", "input": {"text": text},
            "expected": {"lease_type": lease, "deposit_krw": dep, "monthly_rent_krw": mon,
                         "maintenance_fee_krw": maint}, "category": category}


def build():
    rng = random.Random(20261222)
    rows = []

    # ---------- hand-written money ----------
    hand = [
        ("3억 2,500만 원", 325_000_000, "mixed"),
        ("삼천오백만원", 35_000_000, "sino_korean"),
        ("1.5조", 1_500_000_000_000, "decimal_unit"),
        ("5만원", 50_000, "arabic_unit"),
        ("₩12,000", 12_000, "symbol"),
        ("2500만원대", 25_000_000, "approximate"),
        ("전세가 2억 5천", 250_000_000, "implicit_man"),
        ("1억5천만원", 150_000_000, "mixed"),
        ("KRW 1,234,567", 1_234_567, "symbol"),
        ("금 삼백만원정", 3_000_000, "formal"),
        ("약 300만원", 3_000_000, "approximate"),
        ("-5만원", -50_000, "negative"),
        ("이천삼백억 원", 230_000_000_000, "sino_korean"),
        ("7천원", 7_000, "arabic_unit"),
        ("십만원", 100_000, "sino_korean"),
        ("만원", 10_000, "unit_only"),
        ("백원", 100, "sino_korean"),
        ("3.5억", 350_000_000, "decimal_unit"),
        ("1조 2,000억", 1_200_000_000_000, "mixed"),
        ("두 개", None, "no_amount"),
    ]
    for t, v, c in hand:
        rows.append(rec_money(t, v, c, approximate=(c == "approximate")))

    # ---------- generated money ----------
    def rand_amount():
        scale = rng.choice(["won", "man", "man", "eok", "eok", "jo"])
        if scale == "won":
            return rng.randint(1, 9999) * rng.choice([1, 10, 100])
        if scale == "man":
            return rng.randint(1, 9999) * 10_000 + rng.choice([0, 0, 0, rng.randint(1, 9) * 1000])
        if scale == "eok":
            return rng.randint(1, 9999) * 10**8 + rng.choice([0, rng.randint(1, 9999) * 10**4])
        return rng.randint(1, 99) * 10**12 + rng.choice([0, rng.randint(1, 9999) * 10**8])

    seen = {r["input"]["text"] for r in rows}
    styles = ["arabic_spaced", "arabic_compact", "sino", "won_suffix", "symbol", "krw_code"]
    count = 0
    while count < 110:
        n = rand_amount()
        st = rng.choice(styles)
        if st == "arabic_spaced":
            t = arabic_korean(n, True) + rng.choice([" 원", "원", ""])
        elif st == "arabic_compact":
            t = arabic_korean(n, False) + "원"
        elif st == "sino":
            if n % 1000 and n % 10000:
                continue
            t = sino_full(n) + rng.choice(["원", " 원"])
        elif st == "won_suffix":
            t = f"{n:,}원"
        elif st == "symbol":
            t = f"₩{n:,}"
        else:
            t = f"KRW {n:,}"
        if t in seen:
            continue
        seen.add(t)
        rows.append(rec_money(t, n, st))
        count += 1

    # decimal + unit style (e.g. 2.5억, 1.2조, 3.7만)
    count = 0
    while count < 20:
        unit, mult = rng.choice([("만", 10**4), ("억", 10**8), ("조", 10**12)])
        whole = rng.randint(1, 30)
        frac = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 25, 75])
        val = whole + frac / (10 if frac < 10 else 100)
        n = val * mult
        if n != int(n):
            continue
        t = f"{whole}.{frac}{unit}" + rng.choice(["", " 원", "원"])
        if t in seen:
            continue
        seen.add(t)
        rows.append(rec_money(t, int(n), "decimal_unit"))
        count += 1

    # approximate suffix style
    count = 0
    while count < 12:
        n = rng.randint(1, 999) * rng.choice([10**4, 10**6, 10**7])
        suf = rng.choice(["대", " 정도", "쯤", " 가량", " 안팎"])
        t = arabic_korean(n, False) + "원" + suf
        if t in seen:
            continue
        seen.add(t)
        rows.append(rec_money(t, n, "approximate", approximate=True))
        count += 1

    # ---------- hand-written rent ----------
    hand_r = [
        ("보증금 1000/65", "wolse", 10_000_000, 650_000, None, "slash_shorthand"),
        ("전세 3.5억", "jeonse", 350_000_000, 0, None, "jeonse"),
        ("월세 5000에 120 관리비 15", "wolse", 50_000_000, 1_200_000, 150_000, "e_connector"),
        ("반전세 2억/40", "banjeonse", 200_000_000, 400_000, None, "banjeonse"),
        ("1000/65", "wolse", 10_000_000, 650_000, None, "slash_shorthand"),
        ("월세 50/50", "wolse", 500_000, 500_000, None, "slash_shorthand"),
        ("전세 2억 5천", "jeonse", 250_000_000, 0, None, "jeonse"),
        ("관리비 없음 월세 300/30", "wolse", 3_000_000, 300_000, 0, "maintenance"),
        ("월세 1억/100 관리비 10만원", "wolse", 100_000_000, 1_000_000, 100_000, "maintenance"),
        ("보증금 5천만원 월세 60만원", "wolse", 50_000_000, 600_000, None, "labeled"),
        ("월세 500/45/5", "wolse", 5_000_000, 450_000, 50_000, "triple_slash"),
        ("전세 1억", "jeonse", 100_000_000, 0, None, "jeonse"),
    ]
    for h in hand_r:
        rows.append(rec_rent(*h))
    seen_r = {h[0] for h in hand_r}

    count = 0
    while count < 70:
        kind = rng.choice(["wolse", "wolse", "wolse", "jeonse", "banjeonse"])
        maint = None
        maint_txt = ""
        if kind == "jeonse":
            eok = rng.randint(0, 15)
            man = rng.choice([0, 1000, 2000, 3000, 5000, 7000, 8000])
            dep = eok * 10**8 + man * 10**4
            if dep == 0:
                continue
            if eok and man:
                amt = f"{eok}억 {man}"  # implicit 만 (e.g. 2억 5000)
                amt = f"{eok}억 {man // 1000}천" if man % 1000 == 0 else amt
            elif eok:
                amt = rng.choice([f"{eok}억", f"{eok}.5억"])
                if amt.endswith(".5억"):
                    dep = int((eok + 0.5) * 10**8)
            else:
                amt = f"{man}만"
            t = rng.choice(["전세 ", "전세보증금 ", "전세: "]) + amt + ("" if amt.endswith("천") else rng.choice(["", "원"]))
            mon = 0
            cat = "jeonse"
        else:
            dep_man = rng.choice([100, 200, 300, 500, 1000, 2000, 3000, 5000, 10000, 15000, 20000])
            mon_man = rng.choice([25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 80, 90, 100, 120, 150])
            if kind == "banjeonse":
                dep_man = rng.choice([15000, 20000, 25000, 30000])
                mon_man = rng.choice([30, 40, 50, 60])
            dep = dep_man * 10**4
            mon = mon_man * 10**4
            if rng.random() < 0.45:
                m = rng.choice([0, 3, 5, 7, 8, 10, 12, 15, 20])
                maint = m * 10**4
                maint_txt = " 관리비 없음" if m == 0 else f" 관리비 {m}"
            fmt = rng.choice(["slash", "e", "unit_slash"])
            if fmt == "slash":
                core = f"{dep_man}/{mon_man}"
            elif fmt == "e":
                core = f"{dep_man}에 {mon_man}"
            else:
                d_txt = f"{dep_man // 10000}억" if dep_man % 10000 == 0 else f"{dep_man}만"
                core = f"{d_txt}/{mon_man}만"
            label = "반전세 " if kind == "banjeonse" else rng.choice(["월세 ", "보증금 ", ""])
            t = label + core + maint_txt
            cat = kind if kind == "banjeonse" else fmt
        if t in seen_r:
            continue
        seen_r.add(t)
        rows.append(rec_rent(t, kind, dep, mon, maint, cat))
        count += 1

    # ids + verification against reference implementation
    mismatches = []
    for i, r in enumerate(rows, 1):
        r["id"] = f"kmr-{i:04d}"
        if r["task"] == "parse_korean_money":
            got = parse_korean_money(r["input"]["text"])
            if got["krw"] != r["expected"]["krw"] or got["approximate"] != r["expected"]["approximate"]:
                mismatches.append((r["id"], r["input"]["text"], r["expected"], got["krw"], got["approximate"]))
        else:
            got = parse_korean_rent(r["input"]["text"])
            for k, v in r["expected"].items():
                if got[k] != v:
                    mismatches.append((r["id"], r["input"]["text"], r["expected"], {kk: got[kk] for kk in r["expected"]}))
                    break
    ordered = [{"id": r["id"], **{k: v for k, v in r.items() if k != "id"}} for r in rows]
    return ordered, mismatches


if __name__ == "__main__":
    rows, mism = build()
    out = HERE / "korean-money-rent-benchmark-v1.jsonl"
    with out.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    nm = sum(1 for r in rows if r["task"] == "parse_korean_money")
    print(f"rows={len(rows)} money={nm} rent={len(rows)-nm} mismatches={len(mism)}")
    for m in mism:
        print("MISMATCH", m)
