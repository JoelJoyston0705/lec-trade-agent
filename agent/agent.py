import os, time, json
from typing import Any, TypedDict
from dotenv import load_dotenv
load_dotenv()

from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from tools import ALL_TOOLS

INPUT_COST = 0.15/1_000_000
OUTPUT_COST = 0.60/1_000_000

TOOL_MAP = {t.name: t for t in ALL_TOOLS}

class TokenTracker:
    def __init__(self, budget_tokens=8000):
        self.input_tokens=self.output_tokens=self.tool_calls=self.iterations=0
        self.budget_tokens=budget_tokens
    def add(self,i,o): self.input_tokens+=i; self.output_tokens+=o
    @property
    def total_tokens(self): return self.input_tokens+self.output_tokens
    @property
    def estimated_cost_usd(self): return self.input_tokens*INPUT_COST+self.output_tokens*OUTPUT_COST
    @property
    def budget_exceeded(self): return self.total_tokens>self.budget_tokens
    def summary(self):
        return {"input_tokens":self.input_tokens,"output_tokens":self.output_tokens,
                "total_tokens":self.total_tokens,"estimated_cost_usd":round(self.estimated_cost_usd,6),
                "tool_calls":self.tool_calls,"iterations":self.iterations,
                "budget_tokens":self.budget_tokens,"budget_exceeded":self.budget_exceeded}

class AgentState(TypedDict):
    messages: list; plan: str; tracker: Any
    iteration: int; max_iterations: int; final_answer: str; error: str

SYSTEM = """You are LEC Trade Intelligence Agent for London Export Corporation, a British international trading group.
Answer complex multi-step trade questions using your tools.
Available tools: web_search_tool, calculator_tool, knowledge_base_tool, document_qa_tool, currency_converter_tool, tariff_lookup_tool
CRITICAL RULES:
- Always use calculator_tool for arithmetic. Never calculate mentally.
- Always use currency_converter_tool for currency conversion.
- State your PLAN before calling tools.
- Max {max_iter} iterations total."""

def planner_node(state):
    tracker = state["tracker"]; tracker.iterations += 1
    if tracker.budget_exceeded:
        return {**state,"final_answer":f"Budget exceeded ({tracker.total_tokens} tokens)","error":"BUDGET"}
    if state["iteration"] >= state["max_iterations"]:
        return {**state,"final_answer":"Max iterations reached","error":"MAX_ITER"}
    api_key = os.getenv("OPENAI_API_KEY","")
    if not api_key:
        return {**state,"final_answer":"No API key found","error":"NO_KEY"}
    model = ChatOpenAI(
        model=os.getenv("LLM_MODEL","gpt-4o-mini"),
        temperature=0,
        api_key=api_key
    ).bind_tools(ALL_TOOLS)
    msgs = [SystemMessage(content=SYSTEM.format(max_iter=state["max_iterations"]))]
    msgs += state["messages"]
    try:
        r = model.invoke(msgs)
        if hasattr(r,"usage_metadata") and r.usage_metadata:
            tracker.add(r.usage_metadata.get("input_tokens",0),r.usage_metadata.get("output_tokens",0))
        if hasattr(r,"tool_calls") and r.tool_calls:
            tracker.tool_calls += len(r.tool_calls)
        plan = state.get("plan","")
        if r.content and "PLAN:" in str(r.content): plan = str(r.content)
        return {**state,"messages":state["messages"]+[r],"plan":plan,"iteration":state["iteration"]+1}
    except Exception as e:
        return {**state,"error":str(e),"final_answer":f"Error: {e}","iteration":state["iteration"]+1}

def tool_executor_node(state):
    """Execute tool calls manually — avoids ToolNode version issues."""
    msgs = state["messages"]
    last = msgs[-1]
    if not (hasattr(last,"tool_calls") and last.tool_calls):
        return state
    tool_messages = []
    for tc in last.tool_calls:
        tool_name = tc["name"]
        tool_args = tc["args"]
        tool_id = tc["id"]
        try:
            tool = TOOL_MAP.get(tool_name)
            if tool is None:
                result = f"Error: tool '{tool_name}' not found. Available: {list(TOOL_MAP.keys())}"
            else:
                result = tool.invoke(tool_args)
        except Exception as e:
            result = f"Tool error: {str(e)}"
        tool_messages.append(ToolMessage(content=str(result), tool_call_id=tool_id))
    return {**state,"messages":msgs+tool_messages}

def should_continue(state):
    if state.get("error") or state.get("final_answer"): return "end"
    msgs = state["messages"]
    if not msgs: return "end"
    last = msgs[-1]
    if hasattr(last,"tool_calls") and last.tool_calls: return "tools"
    return "end"

def extract_final(state):
    if state.get("final_answer"): return state
    for m in reversed(state["messages"]):
        if isinstance(m,AIMessage) and m.content:
            return {**state,"final_answer":str(m.content)}
    return {**state,"final_answer":"No answer generated."}

def create_agent():
    g = StateGraph(AgentState)
    g.add_node("planner", planner_node)
    g.add_node("tools", tool_executor_node)
    g.add_node("finalise", extract_final)
    g.set_entry_point("planner")
    g.add_conditional_edges("planner", should_continue, {"tools":"tools","end":"finalise"})
    g.add_edge("tools","planner")
    g.add_edge("finalise", END)
    return g.compile()

def run_agent(query, budget_tokens=None, max_iterations=None):
    budget = budget_tokens or int(os.getenv("MAX_TOKENS_BUDGET",8000))
    max_iter = max_iterations or int(os.getenv("MAX_ITERATIONS",10))
    tracker = TokenTracker(budget_tokens=budget)
    agent = create_agent()
    state = AgentState(messages=[HumanMessage(content=query)],plan="",tracker=tracker,
                       iteration=0,max_iterations=max_iter,final_answer="",error="")
    start = time.time()
    try:
        result = agent.invoke(state)
        return {"query":query,"answer":result.get("final_answer","No answer"),"plan":result.get("plan",""),
                "token_usage":tracker.summary(),"success":not bool(result.get("error")),
                "error":result.get("error",""),"duration_seconds":round(time.time()-start,2)}
    except Exception as e:
        return {"query":query,"answer":f"Critical error: {e}","plan":"","token_usage":tracker.summary(),
                "success":False,"error":str(e),"duration_seconds":round(time.time()-start,2)}
