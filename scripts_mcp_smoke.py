"""MCP smoke test: lists tools and calls each of the 7 tools. Usage: python scripts_mcp_smoke.py [url]"""
import asyncio, json, sys
from mcp.client.session import ClientSession
from mcp.client.streamable_http import streamable_http_client

async def main(url):
    async with streamable_http_client(url) as streams:
        async with ClientSession(streams[0], streams[1]) as s:
            await s.initialize()
            tools = await s.list_tools()
            names = [t.name for t in tools.tools]
            print("tools:", names)
            calls = [
                ("parse_korean_money", {"text": "삼천오백만원"}),
                ("parse_korean_rent", {"text": "월세 5000에 120 관리비 15"}),
                ("convert_area", {"value": 32, "from_unit": "평"}),
                ("is_korean_holiday", {"date": "2025-10-08"}),
                ("add_business_days", {"date": "2026-09-23", "days": 3}),
                ("check_brn_checksum", {"brn": "1234567891"}),
                ("romanize_korean", {"text": "독립문"}),
            ]
            ok = 0
            for n, a in calls:
                res = await s.call_tool(n, a)
                data = getattr(res, "structured_content", None)
                if data is None:
                    data = json.loads(res.content[0].text)
                ok += 1
                print(n, "->", json.dumps(data, ensure_ascii=False)[:240])
            print(f"MCP calls ok: {ok}/{len(calls)}")

asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000/mcp"))
