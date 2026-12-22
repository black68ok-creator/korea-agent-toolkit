# Korean Money & Real-Estate Lease Benchmark v1 (JSONL)

**A verified evaluation set for testing how well LLMs and AI agents understand Korean money and rental expressions.**

## What's inside

- `korean-money-rent-benchmark-v1.jsonl` — **244 labeled examples** (162 Korean money expressions + 82 real-estate lease expressions).
- `generate_dataset.py` — the deterministic generator (seeded) used to build the synthetic portion, so you can extend the set.

Every row is a JSON object:

```json
{"id": "kmr-0001", "task": "parse_korean_money", "input": {"text": "3억 2,500만 원"}, "expected": {"krw": 325000000, "approximate": false}, "category": "mixed"}
{"id": "kmr-0163", "task": "parse_korean_rent", "input": {"text": "보증금 1000/65"}, "expected": {"lease_type": "wolse", "deposit_krw": 10000000, "monthly_rent_krw": 650000, "maintenance_fee_krw": null}, "category": "slash_shorthand"}
```

## Coverage

- **Money:** Arabic numerals with 만/억/조 units, mixed spacing and commas, Sino-Korean numerals (삼천오백만원), decimals (1.5조, 3.5억), ₩ / KRW symbols, formal style (금 삼백만원정), approximate suffixes (대, 정도, 쯤, 가량, 안팎), implicit 만 (2억 5천), negatives, and a no-amount control.
- **Leases:** 전세, 월세, 반전세; slash shorthand `1000/65` (만원 units), `5000에 120` connector, explicit units (`5000만/65만`), maintenance fees (관리비, 관리비 없음), triple slash `500/45/5`.

## How labels were made

All examples are **synthetic**: each expression was constructed from known numeric components, and the ground-truth label is computed from those components, not from a model's output. Every label was then cross-checked against a deterministic reference parser (0 mismatches). No personal data, listings, or scraped content is included.

## Use cases

- Benchmark LLM / agent accuracy on Korean financial and real-estate text.
- Regression tests for parsers, RAG pipelines, and Korean fintech assistants.
- Few-shot examples for prompting.

## License (draft)

Suggested: free for evaluation and commercial internal use; no redistribution of the raw file. Final license to be chosen by the seller before listing.

---
*Draft product description — not listed or published.*
