"""FastAPI application for LEC Trade Agent."""
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from agent import run_agent

app = FastAPI(
    title="LEC AI Trade Agent",
    description="Production agentic system for international trade intelligence",
    version="1.0.0"
)

class QueryRequest(BaseModel):
    query: str
    budget_tokens: int = 8000
    max_iterations: int = 10

class QueryResponse(BaseModel):
    query: str
    answer: str
    plan: str
    token_usage: dict
    success: bool
    error: str
    duration_seconds: float

@app.get("/health")
def health():
    return {"status": "ok", "service": "LEC AI Trade Agent"}

@app.post("/query", response_model=QueryResponse)
def query_agent(request: QueryRequest):
    """Run the trade agent on a query."""
    if not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    result = run_agent(
        query=request.query,
        budget_tokens=request.budget_tokens,
        max_iterations=request.max_iterations,
    )
    return QueryResponse(**result)

@app.get("/tools")
def list_tools():
    """List available tools."""
    from tools import ALL_TOOLS
    return {"tools": [{"name": t.name, "description": t.description[:100]} for t in ALL_TOOLS]}
