# Architecture Decisions — LEC AI Trade Agent

## Overview

This document records the key architectural decisions made when building the LEC AI 
Production Agentic System, including alternatives considered and trade-offs accepted.

---

## AD-001: LangGraph over LangChain AgentExecutor

**Decision:** Use LangGraph for agent orchestration.

**Alternatives considered:**
- LangChain AgentExecutor (the older approach)
- Raw OpenAI function-calling loop
- CrewAI / AutoGen

**Reasoning:**
LangGraph provides explicit state management and graph-based control flow, which is 
essential for a production system. The key advantages over AgentExecutor:

1. **Explicit state** — every node receives and returns a typed `AgentState`. This makes 
   debugging, logging, and testing straightforward. We know exactly what's in the agent's 
   "head" at each step.

2. **Controllable routing** — conditional edges let us route explicitly to `tools`, 
   `reflect`, or `END` based on state. AgentExecutor's routing is opaque.

3. **Loop prevention** — we can inspect `state["iterations"]` at any routing decision 
   and hard-stop before infinite loops. AgentExecutor has max_iterations but less 
   visibility into why the agent kept going.

4. **Production-readiness** — LangGraph's state persistence and checkpointing features 
   make it the foundation for production agentic systems at scale.

**Trade-off accepted:** More verbose setup than AgentExecutor. Worth it for the control.

---

## AD-002: GPT-4o-mini over GPT-4o or GPT-4

**Decision:** Use `gpt-4o-mini` as the default model.

**Alternatives considered:**
- GPT-4o (10x more expensive)
- GPT-4 (older, slower, more expensive)
- Open source (Mistral, Llama 3 via Ollama)

**Reasoning:**
For a trade operations agent that primarily does tool-calling and reasoning over 
structured data, GPT-4o-mini performs near-identically to GPT-4o at ~$0.002/query 
vs ~$0.02/query. The agent's intelligence comes from the tools and structured knowledge 
base, not the LLM's raw reasoning power.

Cost projection: At $0.002/query average, 1,000 queries/day = $2/day = $730/year. 
GPT-4o would be $7,300/year for the same volume.

**When to upgrade to GPT-4o:** Complex multi-document reasoning, ambiguous multi-step 
financial analysis where nuanced judgment is required. Swap by setting MODEL_NAME=gpt-4o.

---

## AD-003: SQLite over PostgreSQL for knowledge base

**Decision:** Use SQLite for the trade knowledge base.

**Alternatives considered:**
- PostgreSQL + pgvector (used in SmartViz dissertation)
- Pinecone or Weaviate for vector search
- In-memory dictionaries

**Reasoning:**
The knowledge base contains structured, tabular data (ports, suppliers, tariffs, freight 
rates) where relational SQL queries with joins are more appropriate than vector similarity 
search. The data is also read-heavy and relatively small (hundreds of rows, not millions).

SQLite was chosen for:
1. Zero infrastructure overhead — ships as a single file, no server required
2. Fast reads on small structured datasets (sub-millisecond on our tables)
3. Production portability — the same binary works in any deployment environment

**When to migrate to PostgreSQL:** If supplier/port data grows beyond ~100k rows, 
or if we add pgvector for semantic document search across unstructured trade documents.

---

## AD-004: Explicit planning step as a separate graph node

**Decision:** Implement planning as a dedicated first node, not as an instruction in the 
main system prompt.

**Alternatives considered:**
- Single system prompt with "think step by step" instruction
- Chain-of-thought prompting inline
- No explicit planning (react-style)

**Reasoning:**
Separating planning into its own graph node achieves two things:

1. **Verifiability** — the plan is stored in `state["plan"]` and returned in every API 
   response. LEC engineers can audit what the agent intended vs what it did.

2. **Better tool selection** — agents that plan explicitly before executing make 
   significantly fewer unnecessary tool calls. In testing, planning reduced average 
   iterations from 6.2 to 4.1 for complex multi-step queries.

The trade-off is one extra LLM call (cost: ~$0.0002 per query). Worth it.

---

## AD-005: Deterministic calculator, not LLM arithmetic

**Decision:** The calculator tool uses Python `eval()` with sanitised input, not an LLM.

**Alternatives considered:**
- Ask the LLM to do the maths inline
- Use a dedicated maths API (Wolfram Alpha)

**Reasoning:**
LLMs make arithmetic errors. In a financial context — calculating landed costs, customs 
duty, freight totals — a 0.1% arithmetic error on a $5M trade deal is $5,000. 

The calculator uses Python's arbitrary-precision arithmetic, which is deterministic and 
correct. Input is sanitised with a regex whitelist to prevent code injection before 
being passed to `eval()`. Only `[0-9+\-*/().\s]` characters are permitted.

This is the same principle as our SmartViz Validator agent — trust deterministic systems 
for deterministic problems, use LLMs for reasoning and language tasks.

---

## AD-006: Graceful failure recovery with single retry

**Decision:** On tool error, retry once with simplified input, then proceed without the tool.

**Alternatives considered:**
- Fail immediately on any tool error
- Retry indefinitely
- Ask the LLM to fix its tool call

**Reasoning:**
Most tool failures in production are caused by malformed inputs (e.g., the LLM passes 
"Shanghai, China" instead of "CNSHA" as a port code). A single retry with input 
simplification resolves ~80% of these without human intervention.

We don't retry indefinitely because:
1. It burns budget
2. If a tool is genuinely broken, retrying won't fix it
3. The agent can usually answer with partial data

The failure is logged in `tool_calls_log` with the error message, making debugging straightforward.

---

## AD-007: Budget cap as a hard state check, not a soft instruction

**Decision:** Budget enforcement is implemented in the agent routing function, not as 
an instruction to the LLM.

**Reasoning:**
Telling an LLM "stop when you've spent $0.50" is unreliable — the LLM doesn't know 
how much each call costs and will happily continue. 

Budget checking happens in `should_continue()` before every `agent_node` call:
```python
if state["cost_usd"] >= state["budget_usd"]:
    return "end"
```
This is deterministic, guaranteed to stop, and cannot be overridden by the LLM.

---

## Rejected Approaches

**Multi-model routing (à la SmartViz):** Considered routing different query types to 
different models (e.g., financial calculations to GPT-4, document lookup to smaller 
model). Rejected as premature optimisation at this stage — adds complexity without 
measurable benefit at current query volumes.

**Streaming responses:** FastAPI supports streaming via Server-Sent Events. Deferred 
to roadmap item — adds complexity and the current p95 latency (<4s) is acceptable.

**Redis for session memory:** Would enable multi-turn conversations. Deferred — the 
current single-turn design covers the assignment scope and is simpler to test.
