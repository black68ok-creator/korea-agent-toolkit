"""MCP server exposing the 7 Korea Agent Toolkit tools.

Run (stdio, for local MCP clients):      python mcp_server.py
Run (streamable HTTP on /mcp):           python mcp_server.py --http --port 8000
The same MCP instance is also mounted at /mcp inside server.py (combined REST + MCP).
"""
from __future__ import annotations

import argparse

from mcp.server.mcpserver import MCPServer

from korea_agent_toolkit import (
    add_business_days as _add_business_days,
    check_brn_checksum as _check_brn_checksum,
    convert_area as _convert_area,
    is_korean_holiday as _is_korean_holiday,
    parse_korean_money as _parse_korean_money,
    parse_korean_rent as _parse_korean_rent,
    romanize_korean as _romanize_korean,
)
from korea_agent_toolkit.holidays import list_korean_holidays as _list_holidays

mcp = MCPServer(
    name="korea-agent-toolkit",
    version="1.0.0",
    instructions=(
        "Deterministic Korean localization tools: money/number parsing, real-estate lease "
        "parsing, pyeong-sqm conversion, Korean public holidays and business days (2024-2027), "
        "business registration number checksum, and Revised Romanization."
    ),
)


def _err(e: Exception) -> dict:
    return {"ok": False, "error": str(e)}


@mcp.tool(name="parse_korean_money", description="Parse Korean money/number text (e.g. '3억 2,500만 원', '삼천오백만원', '1.5조', '2500만원대') into KRW with formatted output, unit breakdown, confidence and warnings.")
def parse_korean_money(text: str) -> dict:
    try:
        return _parse_korean_money(text)
    except Exception as e:  # pragma: no cover
        return _err(e)


@mcp.tool(name="parse_korean_rent", description="Parse Korean lease strings (e.g. '보증금 1000/65', '전세 3.5억', '월세 5000에 120 관리비 15', '반전세 2억/40') into lease_type, deposit_krw, monthly_rent_krw, maintenance_fee_krw. Bare numbers are read as 만원 units.")
def parse_korean_rent(text: str) -> dict:
    try:
        return _parse_korean_rent(text)
    except Exception as e:  # pragma: no cover
        return _err(e)


@mcp.tool(name="convert_area", description="Convert area between pyeong (평) and square metres (sqm, m2, 제곱미터). 1 평 = 3.305785 m².")
def convert_area(value: float, from_unit: str) -> dict:
    try:
        return _convert_area(value, from_unit)
    except Exception as e:
        return _err(e)


@mcp.tool(name="is_korean_holiday", description="Check whether a date (YYYY-MM-DD, 2024-2027) is an official South Korean public holiday, weekend or business day. Includes substitute holidays, Seollal and Chuseok.")
def is_korean_holiday(date: str) -> dict:
    try:
        return _is_korean_holiday(date)
    except Exception as e:
        return _err(e)


@mcp.tool(name="add_business_days", description="Add (or subtract if negative) N Korean business days to a date (YYYY-MM-DD), skipping weekends and public holidays (2024-2027).")
def add_business_days(date: str, days: int) -> dict:
    try:
        return _add_business_days(date, days)
    except Exception as e:
        return _err(e)


@mcp.tool(name="check_brn_checksum", description="Validate a South Korean Business Registration Number (사업자등록번호, 10 digits) with the official checksum and return normalized XXX-XX-XXXXX format.")
def check_brn_checksum(brn: str) -> dict:
    try:
        return _check_brn_checksum(brn)
    except Exception as e:  # pragma: no cover
        return _err(e)


@mcp.tool(name="romanize_korean", description="Romanize Hangul text with the Revised Romanization of Korean (국어의 로마자 표기법), reflecting liaison, nasalization, lateralization and palatalization.")
def romanize_korean(text: str, capitalize: bool = False) -> dict:
    try:
        return _romanize_korean(text, capitalize=capitalize)
    except Exception as e:
        return _err(e)


@mcp.tool(name="list_korean_holidays", description="Bonus: list all official South Korean public holidays for a year (2024-2027).")
def list_korean_holidays(year: int) -> dict:
    try:
        return _list_holidays(year)
    except Exception as e:
        return _err(e)


TOOL_NAMES = [
    "parse_korean_money", "parse_korean_rent", "convert_area", "is_korean_holiday",
    "add_business_days", "check_brn_checksum", "romanize_korean",
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--http", action="store_true", help="serve streamable HTTP instead of stdio")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    if args.http:
        mcp.run(transport="streamable-http", host=args.host, port=args.port, stateless_http=True)
    else:
        mcp.run()
