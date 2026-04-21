# LEC Trade Intelligence Agent

### Assignment 2 — Production Agentic System | LEC AI Engineer

A production-grade multi-agent system for international trade intelligence, built for London Export Corporation's AI division. The agent orchestrates 6 specialised tools to answer complex, multi-step trade queries — shipping cost calculations, tariff lookups, document compliance checks, and currency conversions.

---

## Architecture Overview

```
User Query
    │
    ▼
┌─────────────┐     ┌──────────────────────────────────────┐
│   FastAPI   │────▶│          LangGraph Agent              │
│  /query     │     │                                      │
└─────────────┘     │  ┌──────────┐    ┌───────────────┐  │
                    │  │ Planner  │───▶│  Tool Router  │  │
                    │  │  (GPT)   │◀───│  (LangGraph)  │  │
                    │  └──────────┘    └───────┬───────┘  │
                    │                          │           │
                    └──────────────────────────┼───────────┘
                                               │
                    ┌──────────────────────────▼───────────┐
                    │              Tool Node               │
                    │  ┌──────┐ ┌──────┐ ┌─────────────┐  │
                    │  │ Web  │ │Calc  │ │  Knowledge  │  │
                    │  │Search│ │      │ │    Base     │  │
                    │  └──────┘ └──────┘ └─────────────┘  │
                    │  ┌──────┐ ┌──────┐ ┌─────────────┐  │
                    │  │ Doc  │ │ FX   │ │   Tariff    │  │
                    │  │  QA  │ │ Conv │ │   Lookup    │  │
                    │  └──────┘ └──────┘ └─────────────┘  │
                    └──────────────────────────────────────┘
```

---

## Quick Start

```bash
# 1. Clone and install
git clone <repo>
cd lec_agent
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env — add your OPENAI_API_KEY and TAVILY_API_KEY

# 3. Run tests (no API keys needed)
pytest tests/ -v

# 4. Start the API server
uvicorn main:app --reload

# 5. Open interactive API docs
Visit: http://localhost:8000/docs

# 6. Query the agent
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"query": "What is the total cost in GBP to import 500 tonnes of steel from Shanghai including all duties?"}'

# 7. Run evaluation suite
python evaluation/run_eval.py
```

---

## The 6 Tools

| Tool                      | Purpose                                                | Data Source                    |
| ------------------------- | ------------------------------------------------------ | ------------------------------ |
| `web_search_tool`         | Real-time trade news, tariff updates, commodity prices | Tavily API (mock fallback)     |
| `calculator_tool`         | Deterministic arithmetic — freight, margins, duties    | Pure Python AST eval           |
| `knowledge_base_tool`     | Port data, shipping routes, supplier directories       | Structured mock DB             |
| `document_qa_tool`        | Letter of Credit, customs compliance rules             | BM25 over trade documents      |
| `currency_converter_tool` | Live FX rates — GBP, USD, CNY, EUR, AED, SGD           | Frankfurter API (free, no key) |
| `tariff_lookup_tool`      | UK import duties, anti-dumping rates, HS codes         | Mock UK Trade Tariff data      |

---

## Example Queries

```
# Multi-tool, multi-step
"What is the total landed cost in GBP to import 500 tonnes of hot-rolled
steel from Shanghai, including shipping, anti-dumping duty, and VAT?"

# Document compliance
"What documents are required for Letter of Credit LC-2026-LEC-0047
and are partial shipments permitted?"

# Route comparison
"Compare shipping costs and transit times from Shanghai to Felixstowe
versus Rotterdam. Show cost difference in USD."

# Full shipment plan
"Plan a complete shipment of 500 tonnes of steel from Baosteel Shanghai
to LEC London — total days, landed cost in GBP, required documents."
```

---

## Agent Behaviour

**Planning:** The agent states an explicit plan before calling any tools:

```
PLAN: [1: Look up tariff rates for steel] → [2: Get shipping route data] →
      [3: Calculate CIF value] → [4: Apply anti-dumping duty] →
      [5: Add VAT] → [6: Convert to GBP] → [Final: Present total landed cost]
```

**Token Budget:** Hard limit of 8,000 tokens per query (configurable). Agent rejects requests when exceeded — prevents runaway costs.

**Iteration Limit:** Maximum 10 LLM calls per query — prevents infinite loops.

**Graceful Recovery:** Tool failures are caught and reported to the LLM, which retries with different parameters or selects an alternative approach.

---

## Evaluation Results

Run `python evaluation/run_eval.py` to reproduce. Results saved to `evaluation/results.json`.

| Metric                  | Value       |
| ----------------------- | ----------- |
| Overall success rate    | 70% (7/10)  |
| Easy queries            | 100% (2/2)  |
| Medium queries          | 80% (4/5)   |
| Hard queries            | 33% (1/3)   |
| Avg tokens/query        | 2,907       |
| Avg latency             | 6.7s        |
| Total cost (10 queries) | $0.0058 USD |

---

## Project Structure

```
lec_agent/
├── main.py                    # FastAPI app
├── requirements.txt
├── .env.example
├── agent/
│   └── agent.py               # LangGraph agent, state, token tracker
├── tools/
│   ├── web_search.py          # Tool 1
│   ├── calculator.py          # Tool 2
│   ├── knowledge_base.py      # Tool 3
│   ├── document_qa.py         # Tool 4
│   ├── currency_converter.py  # Tool 5
│   └── tariff_lookup.py       # Tool 6
├── data/
│   └── letter_of_credit.txt   # Mock LC document
├── evaluation/
│   ├── queries.py             # 10 graded test queries
│   └── run_eval.py            # Evaluation harness
└── tests/
    ├── test_tools.py          # Unit tests (67 tests, no API key needed)
    └── test_agent.py          # Integration tests
```

---

## Known Failure Modes

See `docs/architecture.md` for full failure mode analysis.

**Short version:**

1. **Web search fallback** — Without a Tavily API key, mock responses are used. Real-world queries may drift.
2. **Knowledge base is mock** — Shipping rates, port data, and supplier info are representative but not live.
3. **Parallel execution** — LangGraph ToolNode handles parallel tool calls natively when the LLM requests them. Concurrency at 100+ users would require Redis-backed state and a proper task queue.
4. **Calculator edge cases** — Complex nested expressions with unusual syntax may fail; the agent will surface the error to the user.

---

## AI Usage Note

See `docs/ai_usage.md` for full disclosure of AI tool usage during development.
