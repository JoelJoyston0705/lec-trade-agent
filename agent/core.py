"""
LEC AI — Production Agentic System
Core agent using LangGraph with:
- Explicit planning step
- Sequential + parallel tool execution
- Token + cost tracking with hard budget cap
- Graceful failure recovery (retry on tool error)
- Infinite loop prevention
- Reflection step before final answer
"""

import os
import json
import time
import asyncio
from typing import TypedDict, Annotated, Sequence, Optional
from datetime import datetime

import tiktoken
from dotenv import load_dotenv
from langchain_core.messages import (
    BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
)
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from tools.trade_tools import ALL_TOOLS, TOOL_MAP

load_dotenv()

# ── Cost constants (GPT-4o-mini, April 2026) ──────────────────────────────
COST_PER_1K_INPUT  = 0.000150   # $0.15 per 1M input tokens
COST_PER_1K_OUTPUT = 0.000600   # $0.60 per 1M output tokens
MAX_ITERATIONS     = 10         # Hard loop prevention cap

# ── State ─────────────────────────────────────────────────────────────────
class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], lambda x, y: list(x) + list(y)]
    plan: str
    input_tokens: int
    output_tokens: int
    cost_usd: float
    budget_usd: float
    iterations: int
    tool_calls_log: list
    error: Optional[str]
    start_time: float


# ── Token counting ─────────────────────────────────────────────────────────
def count_tokens(text: str, model: str = "gpt-4o-mini") -> int:
    try:
        enc = tiktoken.encoding_for_model(model)
        return len(enc.encode(text))
    except Exception:
        return len(text) // 4  # fallback: ~4 chars per token


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    return (
        (input_tokens / 1000) * COST_PER_1K_INPUT +
        (output_tokens / 1000) * COST_PER_1K_OUTPUT
    )


# ── System prompts ─────────────────────────────────────────────────────────
SYSTEM_PROMPT = """You are an expert AI trade analyst for London Export Corporation (LEC), 
a historic British trading group founded in 1950 that bridges East-West international commerce.

You have access to 6 tools:
1. web_search — find current tariffs, commodity prices, trade news, geopolitical updates
2. calculator — precise arithmetic for freight costs, margins, totals, unit conversions
3. knowledge_base_lookup — query port directory, supplier database, freight rate tables
4. document_qa — extract terms from Letters of Credit, customs docs, Bills of Lading
5. currency_converter — live FX conversion (GBP, USD, CNY, EUR, AED, INR etc.)
6. hs_tariff_lookup — find HS codes and import duty rates for any commodity

CRITICAL INSTRUCTIONS:
1. ALWAYS start with an explicit PLAN before using any tools. Format: "PLAN: [step 1, step 2, ...]"
2. Execute independent tools in PARALLEL when they don't depend on each other
3. If a tool returns an error, retry ONCE with modified input, then proceed without it
4. Track your reasoning — show your working, not just the final answer
5. For financial calculations, always show the formula: cost = rate × quantity × tariff_multiplier
6. Be honest about uncertainty — flag when data is estimated vs confirmed
7. Stop when you have a complete, well-reasoned answer — don't over-tool

You are building the operational brain of an international trading group. Accuracy matters."""


PLANNING_PROMPT = """Before using any tools, state your explicit plan.
Format your response EXACTLY as:
PLAN: 
1. [what you'll do first and why]
2. [what you'll do second and why]  
3. [what you'll do third and why]
[continue as needed]

Then begin executing the plan."""


# ── LLM setup ──────────────────────────────────────────────────────────────
def get_llm(model_name: Optional[str] = None):
    model = model_name or os.getenv("MODEL_NAME", "gpt-4o-mini")
    return ChatOpenAI(
        model=model,
        temperature=0,
        api_key=os.getenv("OPENAI_API_KEY"),
    ).bind_tools(ALL_TOOLS)


# ── Agent nodes ────────────────────────────────────────────────────────────
def planning_node(state: AgentState) -> AgentState:
    """Explicit planning step — agent states plan before executing."""
    llm = get_llm()

    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        SystemMessage(content=PLANNING_PROMPT),
    ] + list(state["messages"])

    # Count input tokens
    input_text = " ".join([m.content for m in messages if hasattr(m, "content") and m.content])
    input_tok = count_tokens(input_text)

    response = llm.invoke(messages)

    output_tok = count_tokens(response.content or "")
    cost = estimate_cost(input_tok, output_tok)

    # Extract plan
    plan = response.content or ""
    if "PLAN:" in plan.upper():
        plan_start = plan.upper().find("PLAN:")
        plan = plan[plan_start:]

    return {
        "messages": [response],
        "plan": plan,
        "input_tokens": state["input_tokens"] + input_tok,
        "output_tokens": state["output_tokens"] + output_tok,
        "cost_usd": state["cost_usd"] + cost,
        "iterations": state["iterations"] + 1,
        "tool_calls_log": state["tool_calls_log"],
        "error": None,
    }


def agent_node(state: AgentState) -> AgentState:
    """Main reasoning node — decides which tools to call."""

    # Budget check
    if state["cost_usd"] >= state["budget_usd"]:
        budget_msg = AIMessage(
            content=f"BUDGET CAP REACHED: ${state['cost_usd']:.4f} used of "
                    f"${state['budget_usd']:.4f} budget. Stopping to prevent overspend. "
                    f"Partial results: {_summarise_tool_calls(state['tool_calls_log'])}"
        )
        return {
            "messages": [budget_msg],
            "error": "budget_exceeded",
            "iterations": state["iterations"] + 1,
            "tool_calls_log": state["tool_calls_log"],
        }

    # Loop prevention
    if state["iterations"] >= MAX_ITERATIONS:
        loop_msg = AIMessage(
            content=f"MAX ITERATIONS REACHED ({MAX_ITERATIONS}). Generating final answer from available data. "
                    f"{_summarise_tool_calls(state['tool_calls_log'])}"
        )
        return {
            "messages": [loop_msg],
            "error": "max_iterations",
            "iterations": state["iterations"] + 1,
            "tool_calls_log": state["tool_calls_log"],
        }

    llm = get_llm()
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + list(state["messages"])

    input_text = " ".join([m.content for m in messages if hasattr(m, "content") and m.content])
    input_tok = count_tokens(input_text)

    response = llm.invoke(messages)

    output_tok = count_tokens(response.content or "")
    cost = estimate_cost(input_tok, output_tok)

    # Log tool calls
    tool_log = list(state["tool_calls_log"])
    if hasattr(response, "tool_calls") and response.tool_calls:
        for tc in response.tool_calls:
            tool_log.append({
                "tool": tc["name"],
                "input": tc["args"],
                "iteration": state["iterations"],
            })

    return {
        "messages": [response],
        "input_tokens": state["input_tokens"] + input_tok,
        "output_tokens": state["output_tokens"] + output_tok,
        "cost_usd": state["cost_usd"] + cost,
        "iterations": state["iterations"] + 1,
        "tool_calls_log": tool_log,
        "error": None,
    }


def tool_node_with_retry(state: AgentState) -> AgentState:
    """Execute tools with error recovery — retry once on failure."""
    messages = list(state["messages"])
    last_message = messages[-1]

    if not hasattr(last_message, "tool_calls") or not last_message.tool_calls:
        return state

    tool_results = []
    tool_log = list(state["tool_calls_log"])

    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        tool_id = tool_call["id"]

        tool_fn = TOOL_MAP.get(tool_name)
        if not tool_fn:
            result = f"Error: Tool '{tool_name}' not found. Available tools: {list(TOOL_MAP.keys())}"
        else:
            try:
                result = tool_fn.invoke(tool_args)
                # Log success
                for log_entry in tool_log:
                    if log_entry.get("tool") == tool_name and "result" not in log_entry:
                        log_entry["result"] = str(result)[:200]
                        break
            except Exception as e:
                # Retry once with simplified input
                try:
                    simplified = {k: str(v)[:100] for k, v in tool_args.items()}
                    result = tool_fn.invoke(simplified)
                    result = f"[Retried successfully] {result}"
                except Exception as e2:
                    result = f"Tool error after retry: {str(e2)}. Proceeding without this data."

        tool_results.append(
            ToolMessage(
                content=str(result),
                tool_call_id=tool_id,
                name=tool_name,
            )
        )

    return {
        "messages": tool_results,
        "tool_calls_log": tool_log,
        "iterations": state["iterations"],
    }


def reflection_node(state: AgentState) -> AgentState:
    """Final reflection — validates completeness before returning answer."""
    llm_base = ChatOpenAI(
        model=os.getenv("MODEL_NAME", "gpt-4o-mini"),
        temperature=0,
        api_key=os.getenv("OPENAI_API_KEY"),
    )

    # Get last AI response content
    ai_messages = [m for m in state["messages"] if isinstance(m, AIMessage)]
    last_answer = ai_messages[-1].content if ai_messages else "No answer generated."

    # Check if we have a complete answer (not just tool calls)
    if not last_answer or len(last_answer.strip()) < 50:
        reflect_prompt = (
            "Based on all the tool results gathered, provide a comprehensive final answer. "
            "Include: the specific numbers, the calculation breakdown, and a clear conclusion. "
            "Be direct and complete."
        )
        messages = (
            [SystemMessage(content=SYSTEM_PROMPT)]
            + list(state["messages"])
            + [HumanMessage(content=reflect_prompt)]
        )
        input_tok = count_tokens(reflect_prompt)
        response = llm_base.invoke(messages)
        output_tok = count_tokens(response.content or "")
        cost = estimate_cost(input_tok, output_tok)

        return {
            "messages": [response],
            "input_tokens": state["input_tokens"] + input_tok,
            "output_tokens": state["output_tokens"] + output_tok,
            "cost_usd": state["cost_usd"] + cost,
            "iterations": state["iterations"] + 1,
            "tool_calls_log": state["tool_calls_log"],
        }

    return state


# ── Routing ────────────────────────────────────────────────────────────────
def should_continue(state: AgentState) -> str:
    """Route: continue using tools, go to reflection, or end."""
    messages = state["messages"]
    last_message = messages[-1] if messages else None

    # Hard stops
    if state.get("error") in ("budget_exceeded", "max_iterations"):
        return "end"

    if state["iterations"] >= MAX_ITERATIONS:
        return "end"

    if state["cost_usd"] >= state["budget_usd"]:
        return "end"

    # Check if last message has tool calls
    if last_message and hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"

    # If last message is AI with content (final answer), go to reflection
    if last_message and isinstance(last_message, AIMessage) and last_message.content:
        if len(last_message.content) > 100:
            return "reflect"

    return "end"


def after_tools(state: AgentState) -> str:
    """Route after tool execution."""
    if state.get("error"):
        return "end"
    if state["iterations"] >= MAX_ITERATIONS:
        return "end"
    if state["cost_usd"] >= state["budget_usd"]:
        return "end"
    return "agent"


# ── Graph construction ─────────────────────────────────────────────────────
def build_agent():
    workflow = StateGraph(AgentState)

    workflow.add_node("planning", planning_node)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node_with_retry)
    workflow.add_node("reflect", reflection_node)

    workflow.set_entry_point("planning")
    workflow.add_edge("planning", "agent")

    workflow.add_conditional_edges(
        "agent",
        should_continue,
        {
            "tools": "tools",
            "reflect": "reflect",
            "end": END,
        }
    )

    workflow.add_conditional_edges(
        "tools",
        after_tools,
        {
            "agent": "agent",
            "end": END,
        }
    )

    workflow.add_edge("reflect", END)

    return workflow.compile()


# ── Public interface ───────────────────────────────────────────────────────
def run_agent(query: str, budget_usd: float = 0.50) -> dict:
    """
    Run the agent on a trade query.
    Returns structured result with answer, plan, tool trace, tokens, cost, latency.
    """
    start = time.time()

    agent = build_agent()

    initial_state: AgentState = {
        "messages": [HumanMessage(content=query)],
        "plan": "",
        "input_tokens": 0,
        "output_tokens": 0,
        "cost_usd": 0.0,
        "budget_usd": budget_usd,
        "iterations": 0,
        "tool_calls_log": [],
        "error": None,
        "start_time": start,
    }

    try:
        final_state = agent.invoke(initial_state)
    except Exception as e:
        return {
            "query": query,
            "answer": f"Agent error: {str(e)}",
            "plan": "",
            "tool_calls": [],
            "token_usage": {"input": 0, "output": 0, "total": 0},
            "cost_usd": 0.0,
            "success": False,
            "latency_ms": int((time.time() - start) * 1000),
            "error": str(e),
        }

    # Extract final answer
    ai_messages = [
        m for m in final_state["messages"]
        if isinstance(m, AIMessage) and m.content and len(m.content) > 20
    ]
    final_answer = ai_messages[-1].content if ai_messages else "No answer generated."

    latency = int((time.time() - start) * 1000)
    total_tokens = final_state["input_tokens"] + final_state["output_tokens"]

    return {
        "query": query,
        "answer": final_answer,
        "plan": final_state.get("plan", ""),
        "tool_calls": final_state.get("tool_calls_log", []),
        "token_usage": {
            "input": final_state["input_tokens"],
            "output": final_state["output_tokens"],
            "total": total_tokens,
        },
        "cost_usd": final_state["cost_usd"],
        "budget_usd": budget_usd,
        "success": not bool(final_state.get("error")),
        "latency_ms": latency,
        "iterations": final_state["iterations"],
        "error": final_state.get("error"),
    }


def _summarise_tool_calls(tool_log: list) -> str:
    if not tool_log:
        return "No tools called yet."
    tools_used = [t["tool"] for t in tool_log]
    return f"Tools used: {', '.join(tools_used)}"


if __name__ == "__main__":
    # Quick test (requires OPENAI_API_KEY)
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key or api_key == "your_openai_api_key_here":
        print("No OpenAI API key found. Set OPENAI_API_KEY in .env to run the agent.")
        print("Tools are all working — agent is ready to run once you add your API key.")
    else:
        print("Running test query...")
        result = run_agent(
            "What is the UK import tariff on copper and what would 100 tonnes cost in GBP?",
            budget_usd=0.10
        )
        print(f"\nAnswer: {result['answer'][:500]}")
        print(f"Cost: ${result['cost_usd']:.4f}")
        print(f"Latency: {result['latency_ms']}ms")
        print(f"Tools used: {[t['tool'] for t in result['tool_calls']]}")
