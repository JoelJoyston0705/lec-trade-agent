"""Tool 1: Web Search — uses Tavily for real-time trade/tariff/news queries."""
import os
from langchain_core.tools import tool

@tool
def web_search_tool(query: str) -> str:
    """
    Search the web for current information about trade tariffs, shipping routes,
    commodity prices, geopolitical events, and international trade news.
    Use this for any question requiring up-to-date information.
    """
    try:
        from tavily import TavilyClient
        api_key = os.getenv("TAVILY_API_KEY", "")
        if not api_key or api_key == "your_tavily_api_key_here":
            # Fallback mock for testing without API key
            return _mock_web_search(query)
        client = TavilyClient(api_key=api_key)
        results = client.search(query=query, max_results=3)
        output = []
        for r in results.get("results", []):
            output.append(f"Source: {r.get('url', 'N/A')}\n{r.get('content', '')[:400]}")
        return "\n\n---\n\n".join(output) if output else "No results found."
    except Exception as e:
        return f"Web search error: {str(e)}"


def _mock_web_search(query: str) -> str:
    """Mock responses for testing without Tavily API key."""
    query_lower = query.lower()
    if "tariff" in query_lower and "steel" in query_lower:
        return "UK steel import tariffs (2025): Standard rate is 0-25% depending on origin. Post-Brexit UK Global Tariff applies. Chinese steel faces 33.4% anti-dumping duties as of 2024."
    if "shipping" in query_lower and ("shanghai" in query_lower or "china" in query_lower):
        return "Shanghai to Felixstowe/London shipping: Transit time 28-35 days. Average freight rate Q1 2026: $2,800-3,200 per 20ft container (FCL). Bulk cargo rates: $18-25/tonne for steel."
    if "tariff" in query_lower and "textile" in query_lower:
        return "UK textile import tariffs: Generally 12% for garments from China. GSP (Generalised Scheme of Preferences) may reduce this for qualifying countries."
    if "oil" in query_lower or "commodity" in query_lower:
        return "Global commodity markets Q1 2026: Brent crude $82/barrel. Iron ore $105/tonne CFR China. Copper $9,200/tonne LME."
    return f"Search results for '{query}': Recent trade data shows continued growth in UK-China bilateral trade, reaching £90B in 2025. Key sectors: machinery, electronics, textiles, chemicals."
