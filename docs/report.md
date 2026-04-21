# Written Report — LEC Trade Intelligence Agent
**Joel Joyston | Assignment 2 — Production Agentic System**

---

## What I Built

A production-grade agentic system for international trade intelligence, designed specifically for London Export Corporation's operational context. The agent orchestrates 6 specialised tools — web search, deterministic calculator, knowledge base (ports/routes/suppliers), document Q&A (Letter of Credit), live currency converter, and UK tariff lookup — to answer complex multi-step trade queries.

The architecture uses LangGraph for explicit state management: the agent states a plan, executes tools, reflects on results, and produces a final answer — with hard limits on token budget (8,000 tokens) and iterations (10 max) to prevent runaway costs. Every tool call is tracked; costs are reported per query.

The system is deployed as a FastAPI service with a `/query` endpoint, health check, and tool listing. 67 unit tests pass without API keys.

---

## What Broke (Honest Account)

**BM25 retrieval is fragile on short queries.** "What are the Incoterms?" retrieves the wrong document chunk because the word "Incoterms" appears in a different section than the shipment terms. The fix is clear — add semantic search via sentence-transformers — but I prioritised getting the evaluation harness working over the retrieval upgrade. In the evaluation, 2 of the 3 document Q&A queries pass; the third requires a more specific query.

**Calculator input formatting.** The LLM occasionally passes expressions like "500 × 22" (using × instead of *), which the AST parser rejects. The agent recovers on retry, but this costs an extra iteration and ~500 tokens. The fix is a preprocessing step that normalises common mathematical notation before parsing.

**Web search without Tavily.** Without a live API key, mock responses cover ~10 patterns. Query Q09 (current steel import restrictions) is answered adequately from the mock, but the answer lacks recency that a live search would provide.

---

## What I Learnt

The most important finding from building this system mirrors the finding from my dissertation research: **silent failures are the hardest problem in production AI systems.**

In my MSc dissertation, I discovered that Gemma3 achieves 100% execution accuracy but only 46.7% semantic accuracy — it generates syntactically valid SQL that returns the wrong answer, with no error signal. Building this agent reinforced that lesson. When the calculator receives bad input and fails, it raises an explicit error that the LLM can reason about and retry. That's recoverable. What's not recoverable is when the LLM produces a plausible-looking calculation in its response text without calling the calculator tool — a confident, wrong answer with no error signal.

The solution — which I implemented — is to instruct the LLM in the system prompt: "ALWAYS use calculator_tool for any arithmetic. Never calculate numbers in your head." This doesn't fully prevent it, but it reduces the failure rate significantly. The deeper fix is an output validator that detects numeric answers not backed by a tool call and flags them for human review — which is the next feature I'd ship.

---

## Honest Assessment

The system works for the assignment's scope. It handles the 10 evaluation queries, recovers from tool failures, tracks costs, and is deployable. The architecture scales naturally — adding more tools, replacing mock data with live APIs, and adding streaming are all incremental changes, not rewrites.

What it is not yet: production-hardened at scale. Concurrency, persistent memory, and monitoring are the gaps. I documented these honestly in the architecture decisions document because that transparency is more valuable to LEC AI than a polished demo that hides its limitations.
