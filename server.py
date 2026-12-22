"""Korea Agent Toolkit - combined FastAPI REST API (+ OpenAPI docs) and MCP endpoint.

REST:  GET /health, POST/GET /v1/<tool>, GET /docs
MCP:   /mcp (streamable HTTP)

Run: uvicorn server:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import contextlib
import os
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field

from korea_agent_toolkit import __version__
from korea_agent_toolkit.holidays import list_korean_holidays
from mcp_server import TOOL_NAMES, mcp
from mcp_server import (
    add_business_days,
    check_brn_checksum,
    convert_area,
    is_korean_holiday,
    parse_korean_money,
    parse_korean_rent,
    romanize_korean,
)

mcp_app = mcp.streamable_http_app(streamable_http_path="/mcp", stateless_http=True, json_response=True, host="0.0.0.0")


@contextlib.asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield


app = FastAPI(
    title="Korea Agent Toolkit API",
    version=__version__,
    description=(
        "Deterministic Korean localization utilities for AI agents: Korean money parsing, "
        "real-estate lease parsing, pyeong/sqm conversion, public holidays & business days "
        "(2024-2027), business registration number checksum, and Revised Romanization. "
        "MCP endpoint available at /mcp."
    ),
    lifespan=lifespan,
)


class MoneyIn(BaseModel):
    text: str = Field(..., examples=["3억 2,500만 원"])


class RentIn(BaseModel):
    text: str = Field(..., examples=["보증금 1000/65"])


class AreaIn(BaseModel):
    value: float = Field(..., examples=[25])
    from_unit: str = Field(..., examples=["pyeong"])


class DateIn(BaseModel):
    date: str = Field(..., examples=["2026-02-17"])


class BizIn(BaseModel):
    date: str = Field(..., examples=["2026-02-13"])
    days: int = Field(..., examples=[3])


class BrnIn(BaseModel):
    brn: str = Field(..., examples=["123-45-67891"])


class RomIn(BaseModel):
    text: str = Field(..., examples=["안녕하세요"])
    capitalize: bool = False


def _raise(r: dict):
    if isinstance(r, dict) and r.get("ok") is False and "error" in r:
        raise HTTPException(status_code=422, detail=r["error"])
    return r


@app.get("/", include_in_schema=False)
def root():
    return RedirectResponse("/docs")


@app.get("/health", tags=["system"])
def health():
    return {"status": "ok", "service": "korea-agent-toolkit", "version": __version__, "tools": TOOL_NAMES, "mcp_endpoint": "/mcp"}


# ---- POST endpoints ----
@app.post("/v1/parse-korean-money", tags=["tools"])
def post_money(body: MoneyIn):
    return parse_korean_money(body.text)


@app.post("/v1/parse-korean-rent", tags=["tools"])
def post_rent(body: RentIn):
    return parse_korean_rent(body.text)


@app.post("/v1/convert-area", tags=["tools"])
def post_area(body: AreaIn):
    return _raise(convert_area(body.value, body.from_unit))


@app.post("/v1/is-korean-holiday", tags=["tools"])
def post_holiday(body: DateIn):
    return _raise(is_korean_holiday(body.date))


@app.post("/v1/add-business-days", tags=["tools"])
def post_biz(body: BizIn):
    return _raise(add_business_days(body.date, body.days))


@app.post("/v1/check-brn-checksum", tags=["tools"])
def post_brn(body: BrnIn):
    return check_brn_checksum(body.brn)


@app.post("/v1/romanize-korean", tags=["tools"])
def post_rom(body: RomIn):
    return _raise(romanize_korean(body.text, body.capitalize))


@app.get("/v1/holidays/{year}", tags=["tools"], summary="Bonus: list holidays for a year (2024-2027)")
def get_holidays(year: int):
    try:
        return list_korean_holidays(year)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))


# ---- GET variants (query params) for easy agent/browser use ----
@app.get("/v1/parse-korean-money", tags=["tools"])
def get_money(text: str = Query(...)):
    return parse_korean_money(text)


@app.get("/v1/parse-korean-rent", tags=["tools"])
def get_rent(text: str = Query(...)):
    return parse_korean_rent(text)


@app.get("/v1/convert-area", tags=["tools"])
def get_area(value: float = Query(...), from_unit: str = Query(...)):
    return _raise(convert_area(value, from_unit))


@app.get("/v1/is-korean-holiday", tags=["tools"])
def get_holiday(date: str = Query(...)):
    return _raise(is_korean_holiday(date))


@app.get("/v1/add-business-days", tags=["tools"])
def get_biz(date: str = Query(...), days: int = Query(...)):
    return _raise(add_business_days(date, days))


@app.get("/v1/check-brn-checksum", tags=["tools"])
def get_brn(brn: str = Query(...)):
    return check_brn_checksum(brn)


@app.get("/v1/romanize-korean", tags=["tools"])
def get_rom(text: str = Query(...), capitalize: bool = Query(False)):
    return _raise(romanize_korean(text, capitalize))


# MCP streamable HTTP at /mcp (route lives inside mcp_app)
app.mount("/", mcp_app)


def main():
    import uvicorn

    port = int(os.environ.get("ACTOR_WEB_SERVER_PORT") or os.environ.get("PORT") or 8000)
    uvicorn.run(app, host="0.0.0.0", port=port)


if __name__ == "__main__":
    main()
