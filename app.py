"""
FastAPI entry point for LEC AI Production Agentic System.
Exposes POST /query endpoint with structured response.
"""

import os
from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from typing import Optional

import sys
sys.path.insert(0, str(__import__('pathlib').Path(__file__).parent))

from agent.graph import run_agent

app = FastAPI(
    title="LEC AI — Production Agentic System",
    description="Multi-agent trade operations assistant for London Export Corporation",
    version="1.0.0",
)


class QueryRequest(BaseModel):
    query: str = Field(..., description="The trade query to answer")
    budget_tokens: int = Field(4000, description="Max tokens budget for this query")
    prompt_version: str = Field("v1", description="Prompt version: v1 (structured) or v2 (minimal)")


class QueryResponse(BaseModel):
    query: str
    answer: str
    plan: str
    tools_called: list[str]
    tokens_used: int
    cost_usd: float
    iterations: int
    latency_ms: float
    budget_exceeded: bool
    success: bool
    error: Optional[str] = None
    observations_count: int


@app.post("/query", response_model=QueryResponse)
async def query_agent(request: QueryRequest):
    """
    Submit a trade query to the LEC AI agent.
    The agent will plan, execute tools, reflect, and return a grounded answer.
    """
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")

    if not os.getenv("OPENAI_API_KEY"):
        raise HTTPException(
            status_code=500,
            detail="OPENAI_API_KEY not configured. Set it in .env file."
        )

    result = run_agent(
        query=request.query,
        budget_tokens=request.budget_tokens,
        prompt_version=request.prompt_version,
    )
    return QueryResponse(**result)


@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/tools")
def list_tools():
    """List all available tools."""
    from tools.tools import ALL_TOOLS
    return {
        "tools": [
            {"name": t.name, "description": t.description[:100]}
            for t in ALL_TOOLS
        ]
    }
