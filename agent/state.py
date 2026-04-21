"""
Agent state schema for LEC AI Production Agentic System.
Tracks the full lifecycle of a query through the agent graph.
"""

from typing import Any, Optional
from pydantic import BaseModel, Field
from langgraph.graph import MessagesState


class ToolCall(BaseModel):
    tool_name: str
    tool_input: dict
    tool_output: Optional[str] = None
    error: Optional[str] = None
    retries: int = 0
    latency_ms: Optional[float] = None


class AgentState(MessagesState):
    """Full state carried through the LangGraph agent."""

    # The original user query
    query: str = ""

    # Explicit plan produced before any tool calls
    plan: str = ""

    # All tool calls made during this run
    tool_calls: list[ToolCall] = Field(default_factory=list)

    # Current observations from tool outputs
    observations: list[str] = Field(default_factory=list)

    # Final answer
    final_answer: str = ""

    # Token tracking
    tokens_used: int = 0
    tokens_budget: int = 4000
    budget_exceeded: bool = False

    # Cost tracking (USD)
    cost_usd: float = 0.0

    # Iteration counter — prevents infinite loops
    iteration: int = 0
    max_iterations: int = 10

    # Whether agent decided it's done
    finished: bool = False

    # Error state
    error: Optional[str] = None

    # Which tools were called (for response summary)
    tools_called: list[str] = Field(default_factory=list)
