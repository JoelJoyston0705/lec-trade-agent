# Architecture Decisions — LEC Trade Intelligence Agent

## 1. Framework Choice: LangGraph over Raw LangChain

**Decision:** LangGraph for agent orchestration.

**Alternatives considered:**
- Raw LangChain `AgentExecutor` — simpler to set up, but no explicit state graph, harder to add planning nodes and custom routing logic
- OpenAI Assistants API — managed state, but vendor lock-in and no local testing
- CrewAI — good for multi-agent crews but overkill for a single orchestrating agent; adds abstraction without benefit here

**Why LangGraph:**
LangGraph models the agent as an explicit state machine — Planner → Tools → Planner → ... → Finalise. This makes planning, routing, and termination conditions first-class citizens rather than implicit behaviours. When I add parallel tool execution (hard mode), LangGraph's conditional edges handle fan-out naturally. The state dict also makes token tracking and budget enforcement clean — I can inspect and mutate state at every node.

**Trade-off:** More verbose setup than `AgentExecutor`. Worth it for production observability and control.

---

## 2. Model Choice: GPT-4o-mini over GPT-4

**Decision:** `gpt-4o-mini` as default LLM.

**Why:**
- 16× cheaper than GPT-4 ($0.15/1M input vs $2.50/1M input)
- Sufficient for tool-calling orchestration — the intelligence lives in the tools, not in the LLM reasoning itself
- Faster — lower latency per call matters when chaining 4-6 tool calls per query
- Configurable via `LLM_MODEL` env var — swap to `gpt-4o` for hard queries with one config change

**Trade-off:** GPT-4o-mini occasionally produces less precise plans on highly complex queries. The evaluation framework measures this directly — if success rate on hard queries drops below 60%, the playbook is to switch to `gpt-4o`.

---

## 3. 6 Tools Instead of 5 (Assignment Minimum)

**Decision:** Built 6 tools — adding `tariff_lookup_tool` beyond the required 5.

**Why:**
The assignment requires ≥5 tools. I added a dedicated tariff lookup tool separate from the knowledge base because tariff data has fundamentally different characteristics:
- It requires HS code awareness (a specialised taxonomy)
- Anti-dumping duties, safeguard quotas, and VAT chain calculations are distinct from port/logistics data
- Conflating tariff data into the knowledge base would require the agent to reason about which data type it was retrieving — separating them gives cleaner tool semantics and more reliable tool selection by the LLM

This also directly mirrors LEC AI's real operational brain requirements — customs duty calculation and trade compliance are separate concerns from logistics intelligence.

---

## 4. BM25 for Document QA (Not Vector Search)

**Decision:** BM25 (rank-bm25) for document retrieval, not pgvector or FAISS.

**Alternatives considered:**
- FAISS + sentence-transformers — higher semantic recall, but requires model download (~400MB), slower cold start
- pgvector — ideal for production at scale, but adds PostgreSQL dependency for a take-home assignment

**Why BM25:**
For a structured trade document corpus (Letters of Credit, customs declarations), BM25 performs well because queries are typically keyword-rich ("bill of lading", "partial shipment", "CIF Incoterms"). The vocabulary is precise and non-ambiguous. BM25 is also deterministic, requires no model download, and runs in <10ms — important for the p95 latency budget.

**Production upgrade path:** Replace with pgvector + text-embedding-ada-002 for larger document corpora where semantic search matters (e.g., searching across thousands of contracts with varied language).

---

## 5. Token Budget Cap

**Decision:** Hard token limit per query (default 8,000), agent returns partial answer if exceeded.

**Why:**
Without a budget cap, a misbehaving LLM or pathological query can loop indefinitely, burning API credits. The budget is enforced at the start of every planner node call — if exceeded, the agent returns whatever it has computed so far rather than crashing.

**Trade-off:** An extremely complex query might hit the budget before completing. The budget is configurable per-request, so clients can pass `budget_tokens: 20000` for complex queries. This gives the caller control rather than silently degrading quality.

---

## 6. Calculator Tool: AST Eval, Not LLM

**Decision:** The calculator uses Python's AST parser with a whitelist of safe operations — no LLM involvement.

**Why:**
This is the most important architectural decision in the system. LLMs make arithmetic errors. In a financial trade context, a calculation error on a £2.75M steel order has real consequences. The AST-based calculator:
- Is 100% deterministic
- Is provably safe (whitelist of operators only, no `eval()`)
- Never hallucinates
- Returns errors explicitly rather than silently producing wrong numbers

The pattern is: **let the LLM do the reasoning, let deterministic tools do the computation**. This is the correct separation of concerns for production financial AI systems.

---

## Failure Mode Analysis

### What works well
- Single-tool queries (currency conversion, tariff lookup) — near-100% reliability
- Queries matching knowledge base exactly — high success
- Multi-step calculations where each step is unambiguous

### Known failure modes

**1. LLM uses wrong tool for ambiguous queries**
"What are the shipping costs?" — the LLM may call `web_search_tool` instead of `knowledge_base_tool`. Mitigation: tool descriptions are carefully worded with "Use for:" examples. Further mitigation: add a routing step with explicit tool selection rules.

**2. Calculator receives non-expression input**
If the LLM passes "500 tonnes × $22/tonne" instead of "500 * 22", the AST parser fails. The error is surfaced to the LLM which retries with a cleaned expression — but this costs an extra iteration.

**3. Currency converter API timeout**
Frankfurter.app is free and occasionally slow. The 5-second timeout falls back to hardcoded rates — these may be stale by days. In production: use a paid FX API (XE, OANDA) with SLA guarantees.

**4. Web search mock mode**
Without a Tavily key, mock responses cover ~10 query patterns. Queries outside these patterns return a generic response. Measurable: evaluation query Q09 (web search for steel restrictions) will have lower quality without live search.

**5. Concurrency at scale**
Current implementation is stateless per-request but uses in-process rate caching for currency rates. At 100 concurrent users: (a) multiple processes would have separate caches — add Redis, (b) LangGraph state is created fresh per request — no shared state issues, (c) OpenAI rate limits become the bottleneck — add a request queue with backpressure.

---

## What I'd Ship Next (One More Week)

1. **Streaming responses** — Stream tool call results and partial answers to the client via Server-Sent Events. Critical for UX on complex 30-second queries.

2. **Persistent conversation memory** — Store conversation history in PostgreSQL (the system already has pgvector installed). Multi-turn queries like "now calculate the VAT on that" require access to previous answers.

3. **Parallel tool execution** — When the planner identifies independent tool calls (e.g., tariff lookup + currency conversion), execute them concurrently via `asyncio.gather`. Expected 40-60% latency reduction on complex queries.

4. **Evaluation-driven prompt tuning** — Run prompt ablation across 3 system prompt variants, measure success rate delta, deploy the winning prompt. The evaluation harness already supports this.

5. **Production monitoring** — Structured logging (structlog), OpenTelemetry traces, Prometheus metrics endpoint, Grafana dashboard tracking: success rate, p95 latency, cost per query, tool error rates.
