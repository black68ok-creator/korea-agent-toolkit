# Korea Agent Toolkit — Korean localization tools for AI agents (MCP + REST)


<!-- growth-hook-20261227 -->
> **LLMs misread Korean money and lease shorthand.** `3억 2,500만 원` and `월세 5000에 120` are easy to parse wrong if the model guesses the 만/억 units or the 만원 convention in `1000/65`.
>
> **한국어 금액과 임대차 줄임말은 모델이 자주 틀립니다.** `3억 2,500만 원`, `월세 5000에 120`, `1000/65`처럼 만·억 단위와 만원 관례를 추측하면 금액이 달라집니다.

**Quickstart / 빠른 시작:**

```bash
pip install -r requirements.txt
python server.py
curl "localhost:8000/v1/parse-korean-money?text=삼천오백만원"
curl -X POST localhost:8000/v1/parse-korean-rent -H 'content-type: application/json' -d '{"text":"보증금 1000/65"}'
```

- **Matching dataset ($9) / 관련 데이터셋:** [Korean Money & Rent Benchmark Dataset v1](https://apricotgeranium.gumroad.com/l/ulwjju)
- **Free starter ($0) / 무료 스타터:** [Free AI Agent Quickstart Pack v1](https://apricotgeranium.gumroad.com/l/gdzrd)

Give your AI agent reliable, **deterministic** answers to Korean-specific questions that LLMs often get wrong:
Korean money expressions, jeonse/wolse lease shorthand, pyeong ↔ m² conversion, Korean public holidays and business days,
business registration number validation, and official Revised Romanization.

- **MCP server** (streamable HTTP at `/mcp`, or stdio) — plug into Claude, ChatGPT, Cursor, or any MCP client.
- **REST API** with OpenAPI docs at `/docs`.
- **No external calls, no LLM, no data retention** — pure rule-based Python, so results are reproducible and cheap.
- Runs as an **Apify Standby Actor**.

## Tools

| Tool | What it does | Example input | Example output |
| --- | --- | --- | --- |
| `parse_korean_money` | Parses Korean currency/number text (Arabic + 만/억/조 units, Sino-Korean numerals, ₩/KRW, approximate suffixes such as 대/정도) | `"3억 2,500만 원"` | `krw: 325000000`, formatted, unit breakdown, confidence, warnings |
| `parse_korean_rent` | Parses lease listings: 전세 / 월세 / 반전세, `1000/65` shorthand (만원 units), `5000에 120`, 관리비 | `"월세 5000에 120 관리비 15"` | deposit 50,000,000 / monthly 1,200,000 / maintenance 150,000 KRW |
| `convert_area` | pyeong (평) ↔ square metres (m², 제곱미터), 1 평 = 3.305785 m² | `32, "평"` | `105.78512 m²` |
| `is_korean_holiday` | Official South Korean public holidays 2024–2027 incl. substitute holidays (대체공휴일), Seollal, Chuseok, election days, and 노동절/제헌절 from 2026 | `"2025-10-08"` | `is_holiday: true`, `대체공휴일(추석)` |
| `add_business_days` | Adds/subtracts Korean business days, skipping weekends and public holidays | `"2026-09-23", 3` | `"2026-09-30"` |
| `check_brn_checksum` | Validates a 10-digit Business Registration Number (사업자등록번호) checksum; returns `XXX-XX-XXXXX` | `"1234567891"` | `valid: true` |
| `romanize_korean` | Revised Romanization of Korean (국어의 로마자 표기법) with liaison, nasalization, lateralization, palatalization | `"독립문"` | `"dongnimmun"` |

Bonus: `list_korean_holidays(year)` (MCP) / `GET /v1/holidays/{year}` (REST).

## Quick start

```bash
pip install -r requirements.txt
python server.py                 # REST + MCP on port 8000 (or $ACTOR_WEB_SERVER_PORT)
python mcp_server.py             # MCP over stdio
```

REST examples:

```bash
curl localhost:8000/health
curl "localhost:8000/v1/parse-korean-money?text=삼천오백만원"
curl -X POST localhost:8000/v1/parse-korean-rent -H 'content-type: application/json' -d '{"text":"보증금 1000/65"}'
curl "localhost:8000/v1/add-business-days?date=2026-02-13&days=3"
```

MCP client config (streamable HTTP): `{"url": "https://<your-standby-host>/mcp"}`

### REST endpoints

`POST` (JSON body) and `GET` (query params) are supported for each:
`/v1/parse-korean-money`, `/v1/parse-korean-rent`, `/v1/convert-area`, `/v1/is-korean-holiday`,
`/v1/add-business-days`, `/v1/check-brn-checksum`, `/v1/romanize-korean`, plus `/health`, `/docs`, `/openapi.json`.

## Behaviour notes and limits

- **Lease shorthand:** bare numbers in lease strings (e.g. `1000/65`) are read as **만원 units**, the Korean listing convention; each such assumption is reported in `warnings`.
- **Implicit 만:** `"2억 5천"` in a money/jeonse context is read as 2억 5천만, with a warning and slightly lower confidence.
- **Holidays:** coverage is 2024-01-01 to 2027-12-31; other years return an error. Holiday dates falling on weekends are still reported as holidays. Temporary public holidays are included only when officially designated (e.g. 2024-10-01, 2025-01-27).
- **BRN:** a valid checksum does not prove that a business is registered or active.
- **Romanization:** follows pronunciation rules that are regular in spelling. Compound-boundary ㄴ/ㄹ-insertion (e.g. 학여울 → Hangnyeoul) and other lexical exceptions are not inferred.

## Pricing draft (Apify pay-per-event) — DRAFT, not published

| Event | Price (draft) | Notes |
| --- | --- | --- |
| Actor start | $0.005 | Once per Standby session start |
| `parse_korean_money` | $0.002 / call | |
| `parse_korean_rent` | $0.003 / call | |
| `convert_area` | $0.001 / call | |
| `is_korean_holiday` | $0.001 / call | |
| `add_business_days` | $0.002 / call | |
| `check_brn_checksum` | $0.001 / call | checksum only |
| `romanize_korean` | $0.002 / call | |

Free tier idea: first 500 calls/month free. Prices are a proposal only; nothing has been listed or published.

## Development

```bash
pip install -r requirements-dev.txt
pytest -q
```

## License

Proprietary / all rights reserved (update before publishing).

<!-- gumroad-store-links -->
## Related kits on Gumroad / 관련 Gumroad 키트

- **Korean Money & Rent Benchmark Dataset v1** ($9): structured KRW money & jeonse/wolse rent data with a verified schema (JSON/CSV, agent-ready) — [apricotgeranium.gumroad.com/l/ulwjju](https://apricotgeranium.gumroad.com/l/ulwjju)
- **The 2026 AI Agent Economy Playbook** ($19): monetization, distribution, and agent customers — [apricotgeranium.gumroad.com/l/wtrmjv](https://apricotgeranium.gumroad.com/l/wtrmjv)
- **All products / 전체 상품**: [apricotgeranium.gumroad.com](https://apricotgeranium.gumroad.com)
