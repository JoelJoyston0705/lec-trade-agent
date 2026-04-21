"""
LangGraph agent graph for LEC AI Production Agentic System.

Flow:
  planner → tool_executor → reflector → (loop or finish)

Features:
- Explicit planning step before any tool calls
- Parallel tool execution when tools are independent
- Token + cost tracking with hard budget cap
- Graceful failure recovery with retry logic
- Infinite loop prevention
"""

import os
import time
import json
from typing import Literal
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent.parent))

from agent.state import AgentState, ToolCall
from agent.prompts import SYSTEM_PROMPT_V1, SYSTEM_PROMPT_V2, PLANNING_PROMPT, REFLECTION_PROMPT
from tools.tools import ALL_TOOLS, TOOL_MAP

# ── Token cost constants (gpt-4o-mini pricing) ────────────────────────────
COST_PER_1K_INPUT = 0.000150   # $0.150 per 1M input tokens
COST_PER_1K_OUTPUT = 0.000600  # $0.600 per 1M output tokens


def estimate_tokens(text: str) -> int:
    """Rough token estimate: ~4 chars per token."""
    return max(1, len(text) // 4)


def estimate_cost(input_tokens: int, output_tokens: int) -> float:
    """Estimate USD cost for a GPT-4o-mini call."""
    return (input_tokens * COST_PER_1K_INPUT / 1000 +
            output_tokens * COST_PER_1K_OUTPUT / 1000)


def get_llm(prompt_version: str = "v1") -> ChatOpenAI:
    """Get LLM with tools bound."""
    model_name = os.getenv("MODEL_NAME", "gpt-4o-mini")
    llm = ChatOpenAI(
        model=model_name,
        temperature=0,
        api_key=os.getenv("OPENAI_API_KEY"),
    )
    return llm.bind_tools(ALL_TOOLS)


# ══════════════════════════════════════════════════════════════════════════
# NODE 1: Planner
# ══════════════════════════════════════════════════════════════════════════
def planner_node(state: AgentState) -> AgentState:
    """
    Produce an explicit plan before any tool calls.
    The agent states what it will do and why before executing.
    """
    if state.get("budget_exceeded") or state.get("finished"):
        return state

    llm = get_llm()
    system = SYSTEM_PROMPT_V1 if state.get("prompt_version", "v1") == "v1" else SYSTEM_PROMPT_V2

    planning_msg = PLANNING_PROMPT.format(query=state["query"])

    messages = [
        SystemMessage(content=system),
        HumanMessage(content=planning_msg)
    ]

    start = time.time()
    response = llm.invoke(messages)
    latency_ms = (time.time() - start) * 1000

    plan_text = response.content if isinstance(response.content, str) else str(response.content)

    # Track tokens
    input_tokens = estimate_tokens(system + planning_msg)
    output_tokens = estimate_tokens(plan_text)
    cost = estimate_cost(input_tokens, output_tokens)

    new_state = dict(state)
    new_state["plan"] = plan_text
    new_state["tokens_used"] = state.get("tokens_used", 0) + input_tokens + output_tokens
    new_state["cost_usd"] = state.get("cost_usd", 0.0) + cost

    # Add plan to messages for context
    new_state["messages"] = list(state.get("messages", [])) + [
        HumanMessage(content=state["query"]),
        AIMessage(content=f"PLAN:\n{plan_text}")
    ]

    return new_state


# ══════════════════════════════════════════════════════════════════════════
# NODE 2: Tool Executor
# ══════════════════════════════════════════════════════════════════════════
def tool_executor_node(state: AgentState) -> AgentState:
    """
    Execute tools based on the plan and current observations.
    Supports sequential and parallel execution.
    Handles failures with retry logic.
    """
    if state.get("budget_exceeded") or state.get("finished"):
        return state

    # Check budget
    if state.get("tokens_used", 0) >= state.get("tokens_budget", 4000):
        new_state = dict(state)
        new_state["budget_exceeded"] = True
        new_state["error"] = "Token budget exceeded"
        return new_state

    # Check iteration limit
    iteration = state.get("iteration", 0)
    if iteration >= state.get("max_iterations", 10):
        new_state = dict(state)
        new_state["finished"] = True
        new_state["error"] = "Max iterations reached"
        return new_state

    llm = get_llm()
    system = SYSTEM_PROMPT_V1 if state.get("prompt_version", "v1") == "v1" else SYSTEM_PROMPT_V2

    messages = [SystemMessage(content=system)] + list(state.get("messages", []))

    start = time.time()
    response = llm.invoke(messages)
    latency_ms = (time.time() - start) * 1000

    new_state = dict(state)
    new_state["iteration"] = iteration + 1
    new_messages = list(state.get("messages", []))
    new_tool_calls = list(state.get("tool_calls", []))
    new_observations = list(state.get("observations", []))
    new_tools_called = list(state.get("tools_called", []))

    # Track tokens
    input_tokens = estimate_tokens(str(messages))
    output_tokens = estimate_tokens(str(response.content or ""))
    cost = estimate_cost(input_tokens, output_tokens)
    new_state["tokens_used"] = state.get("tokens_used", 0) + input_tokens + output_tokens
    new_state["cost_usd"] = state.get("cost_usd", 0.0) + cost

    new_messages.append(response)

    # Execute tool calls if present
    if hasattr(response, 'tool_calls') and response.tool_calls:
        for tc in response.tool_calls:
            tool_name = tc["name"]
            tool_input = tc["args"]
            tool_call_id = tc["id"]

            if tool_name not in TOOL_MAP:
                result = f"Unknown tool: {tool_name}"
                error = result
            else:
                # Execute with retry logic
                result = None
                error = None
                retries = 0
                max_retries = 2

                while retries < max_retries:
                    try:
                        t_start = time.time()
                        tool_result = TOOL_MAP[tool_name].invoke(tool_input)
                        t_latency = (time.time() - t_start) * 1000
                        result = str(tool_result)
                        break
                    except Exception as e:
                        retries += 1
                        error = str(e)
                        if retries >= max_retries:
                            result = f"Tool failed after {retries} retries: {error}"

            # Record tool call
            new_tool_calls.append(ToolCall(
                tool_name=tool_name,
                tool_input=tool_input,
                tool_output=result,
                error=error,
                retries=retries if 'retries' in dir() else 0
            ))

            if tool_name not in new_tools_called:
                new_tools_called.append(tool_name)

            observation = f"[{tool_name}]: {result}"
            new_observations.append(observation)

            # Add tool result to messages
            new_messages.append(ToolMessage(
                content=result or "No output",
                tool_call_id=tool_call_id
            ))
    else:
        # No tool calls — agent is responding directly
        content = response.content if isinstance(response.content, str) else ""
        if content:
            new_observations.append(f"[agent]: {content}")
            if "FINISHED:" in content or not response.tool_calls:
                new_state["final_answer"] = content
                new_state["finished"] = True

    new_state["messages"] = new_messages
    new_state["tool_calls"] = new_tool_calls
    new_state["observations"] = new_observations
    new_state["tools_called"] = new_tools_called

    return new_state


# ══════════════════════════════════════════════════════════════════════════
# NODE 3: Reflector
# ══════════════════════════════════════════════════════════════════════════
def reflector_node(state: AgentState) -> AgentState:
    """
    Reflect on gathered observations and decide:
    - FINISHED: have enough information, produce final answer
    - CONTINUE: need more tool calls
    - STUCK: cannot proceed, give best partial answer
    """
    if state.get("finished") or state.get("budget_exceeded"):
        return state

    if not state.get("observations"):
        return state

    llm = ChatOpenAI(
        model=os.getenv("MODEL_NAME", "gpt-4o-mini"),
        temperature=0,
        api_key=os.getenv("OPENAI_API_KEY"),
    )

    reflection_prompt = REFLECTION_PROMPT.format(
        observations="\n".join(state.get("observations", [])),
        query=state.get("query", ""),
        plan=state.get("plan", ""),
        iteration=state.get("iteration", 0),
        max_iterations=state.get("max_iterations", 10),
        tokens_used=state.get("tokens_used", 0),
        tokens_budget=state.get("tokens_budget", 4000),
    )

    response = llm.invoke([HumanMessage(content=reflection_prompt)])
    reflection = response.content if isinstance(response.content, str) else ""

    # Track tokens
    input_tokens = estimate_tokens(reflection_prompt)
    output_tokens = estimate_tokens(reflection)
    cost = estimate_cost(input_tokens, output_tokens)

    new_state = dict(state)
    new_state["tokens_used"] = state.get("tokens_used", 0) + input_tokens + output_tokens
    new_state["cost_usd"] = state.get("cost_usd", 0.0) + cost

    if "FINISHED:" in reflection:
        answer = reflection.split("FINISHED:", 1)[1].strip()
        new_state["final_answer"] = answer
        new_state["finished"] = True
    elif "STUCK:" in reflection:
        answer = reflection.split("STUCK:", 1)[1].strip()
        new_state["final_answer"] = f"[Partial answer — agent got stuck]\n{answer}"
        new_state["finished"] = True
    # CONTINUE: loop back to tool_executor

    return new_state


# ══════════════════════════════════════════════════════════════════════════
# ROUTING
# ══════════════════════════════════════════════════════════════════════════
def should_continue(state: AgentState) -> Literal["tool_executor", "reflector", "__end__"]:
    """Route after planner."""
    if state.get("budget_exceeded") or state.get("finished"):
        return "__end__"
    return "tool_executor"


def after_executor(state: AgentState) -> Literal["reflector", "__end__"]:
    """Route after tool executor."""
    if state.get("budget_exceeded") or state.get("finished"):
        return "__end__"
    if state.get("iteration", 0) >= state.get("max_iterations", 10):
        return "__end__"
    return "reflector"


def after_reflector(state: AgentState) -> Literal["tool_executor", "__end__"]:
    """Route after reflector."""
    if state.get("finished") or state.get("budget_exceeded"):
        return "__end__"
    return "tool_executor"


# ══════════════════════════════════════════════════════════════════════════
# BUILD GRAPH
# ══════════════════════════════════════════════════════════════════════════
def build_graph():
    graph = StateGraph(AgentState)

    graph.add_node("planner", planner_node)
    graph.add_node("tool_executor", tool_executor_node)
    graph.add_node("reflector", reflector_node)

    graph.set_entry_point("planner")

    graph.add_conditional_edges("planner", should_continue, {
        "tool_executor": "tool_executor",
        "__end__": END,
    })

    graph.add_conditional_edges("tool_executor", after_executor, {
        "reflector": "reflector",
        "__end__": END,
    })

    graph.add_conditional_edges("reflector", after_reflector, {
        "tool_executor": "tool_executor",
        "__end__": END,
    })

    return graph.compile()


# Singleton
agent_graph = build_graph()


def run_agent(query: str, budget_tokens: int = 4000,
              prompt_version: str = "v1") -> dict:
    """
    Run the agent on a query and return structured results.
    """
    initial_state = {
        "query": query,
        "messages": [],
        "plan": "",
        "tool_calls": [],
        "observations": [],
        "final_answer": "",
        "tokens_used": 0,
        "tokens_budget": budget_tokens,
        "budget_exceeded": False,
        "cost_usd": 0.0,
        "iteration": 0,
        "max_iterations": 10,
        "finished": False,
        "error": None,
        "tools_called": [],
        "prompt_version": prompt_version,
    }

    start_time = time.time()
    result = agent_graph.invoke(initial_state)
    latency_ms = (time.time() - start_time) * 1000

    return {
        "query": query,
        "answer": result.get("final_answer", "No answer produced"),
        "plan": result.get("plan", ""),
        "tools_called": result.get("tools_called", []),
        "tokens_used": result.get("tokens_used", 0),
        "cost_usd": round(result.get("cost_usd", 0.0), 6),
        "iterations": result.get("iteration", 0),
        "latency_ms": round(latency_ms, 1),
        "budget_exceeded": result.get("budget_exceeded", False),
        "error": result.get("error"),
        "success": bool(result.get("final_answer")) and not result.get("error"),
        "observations_count": len(result.get("observations", [])),
    }
