"""
LEC AI Agent — FastAPI REST API
POST /query  — run a trade query through the agent
GET  /health — health check
GET  /tools  — list available tools
"""

import time
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

from agent.core import run_agent, ALL_TOOLS

app = FastAPI(
    title="LEC AI Trade Agent",
    description="Production agentic system for London Export Corporation trade operations",
    version="1.0.0",
)


class QueryRequest(BaseModel):
    query: str = Field(..., description="Trade query to answer", min_length=5)
    budget_usd: float = Field(default=0.50, ge=0.01, le=5.0,
                               description="Max spend in USD")


class TokenUsage(BaseModel):
    input: int
    output: int
    total: int


class QueryResponse(BaseModel):
    query: str
    answer: str
    plan: str
    tool_calls: list
    token_usage: TokenUsage
    cost_usd: float
    budget_usd: float
    success: bool
    latency_ms: int
    iterations: int
    error: Optional[str] = None


@app.post("/query", response_model=QueryResponse)
def query_agent(request: QueryRequest):
    """
    Run a multi-step trade query through the LEC AI agent.

    The agent will:
    1. Create an explicit plan
    2. Execute relevant tools (web search, calculator, knowledge base, etc.)
    3. Reflect and synthesise a final answer

    Budget cap prevents runaway costs. Set budget_usd to control spend.
    """
    try:
        result = run_agent(
            query=request.query,
            budget_usd=request.budget_usd,
        )
        return QueryResponse(
            query=result["query"],
            answer=result["answer"],
            plan=result["plan"],
            tool_calls=result["tool_calls"],
            token_usage=TokenUsage(**result["token_usage"]),
            cost_usd=result["cost_usd"],
            budget_usd=result["budget_usd"],
            success=result["success"],
            latency_ms=result["latency_ms"],
            iterations=result["iterations"],
            error=result.get("error"),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
def health():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "LEC AI Trade Agent",
        "version": "1.0.0",
        "timestamp": time.time(),
    }


@app.get("/tools")
def list_tools():
    """List all available tools and their descriptions."""
    return {
        "tools": [
            {
                "name": t.name,
                "description": t.description[:200],
            }
            for t in ALL_TOOLS
        ],
        "count": len(ALL_TOOLS),
    }
