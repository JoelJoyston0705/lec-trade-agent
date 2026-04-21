# What I'd Ship Next — One More Week

## Priority 1: Parallel Tool Execution
**Why it matters**: Queries like "What is the total duty cost for steel from China?" require tariff_lookup, currency_converter, and calculator. The first two are independent and could run simultaneously. Implementing async parallel execution with a dependency resolver would reduce average query latency by ~35%.
**How**: LangGraph's Send API for parallel branches, asyncio.gather for tool execution, result aggregation before reflection.

## Priority 2: Real Document RAG
**Why it matters**: The mock document Q&A covers three document types with hardcoded content. Real trade operations involve hundreds of document types — Bills of Lading, Certificates of Origin, trade agreements, customs rulings. A real RAG pipeline over actual documents would make this genuinely useful.
**How**: pgvector with text-embedding-ada-002, semantic chunking on document sections, re-ranking with a cross-encoder. 

## Priority 3: Conversation Memory
**Why it matters**: Currently each query is stateless. A trader asking "What's the steel tariff from China?" followed by "And from India?" cannot reference the previous answer. Redis-backed session memory with a sliding window would enable coherent multi-turn conversations.
**How**: Redis session store keyed by session_id, inject last N turns into context, summarise old turns to stay within token budget.

## Priority 4: Live HMRC Trade Tariff Integration
**Why it matters**: The mock tariff data covers 7 commodity types. The real UK Trade Tariff has 10,000+ HS codes with rates that change quarterly. Connecting to the HMRC Trade Tariff API would make every tariff lookup accurate and current.
**How**: HMRC offers a public REST API at api.trade-tariff.service.gov.uk — straightforward integration.

## Priority 5: Monitoring and Cost Dashboard
**Why it matters**: In production, you need to know which query types are expensive, which tools fail most often, and where latency comes from. Without observability you're flying blind.
**How**: OpenTelemetry traces per query, Prometheus metrics (token_usage_total, tool_calls_total, query_latency_p95, cost_per_query), Grafana dashboard. Already have Prometheus/Grafana experience from the distributed whiteboard project.
