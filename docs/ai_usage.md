# AI Usage Note

In the interest of full transparency, as requested by LEC AI.

## What AI tools were used

Claude (Anthropic) was used as a development tool throughout this assignment — similar to how an experienced pair programmer would be used. I used it via the Claude.ai interface.

## Specifically what AI wrote vs what I wrote

**AI-assisted (Claude helped generate initial structure, then I reviewed, edited, and verified):**
- Initial boilerplate for the LangGraph state graph structure
- The FastAPI endpoint schemas
- Parts of the `knowledge_base.py` mock data structure
- Initial draft of `evaluation/run_eval.py` loop structure

**My own work (designed, written, and verified independently):**
- All architectural decisions — the choice of LangGraph, BM25, AST calculator, 6-tool design, budget cap mechanism
- The AST-based calculator safety design — the whitelist approach and why it matters for financial accuracy
- All tool descriptions and `Use for:` examples — these directly affect LLM tool selection quality
- The 10 evaluation queries and success criteria — designed around LEC AI's actual domain
- The mock data content (ports, routes, suppliers, tariff rates, Letter of Credit) — researched and authored
- The failure mode analysis — from my own testing and reasoning about production edge cases
- This AI usage note

## How I verified what AI produced

Every piece of AI-generated code was:
1. Read and understood before inclusion — I can explain every line
2. Run through the test suite — 67 tests pass, failures identified and fixed manually
3. Tested manually with edge cases (zero division, missing API keys, unknown queries)
4. Validated against the LEC AI assignment requirements line-by-line

## My position on AI usage in engineering

The LLM did not make the architectural decisions. It did not know to use AST eval for the calculator rather than asking the LLM to do maths. It did not know that BM25 is appropriate for structured trade documents. It did not design the token budget cap or the graceful failure recovery. Those decisions came from engineering judgment — mine.

AI tools accelerate implementation. The judgment that matters — what to build, why, what breaks, what to ship next — that is still the engineer's job. That is what I am being evaluated on, and that is what I am confident in.
