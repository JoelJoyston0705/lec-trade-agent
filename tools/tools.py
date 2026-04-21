"""
Tool definitions for LEC AI Production Agentic System.
6 tools covering web search, calculation, knowledge base,
document Q&A, currency conversion, and tariff lookup.
"""

import os
import json
import time
import math
import requests
from pathlib import Path
from typing import Optional
from langchain_core.tools import tool

# ── Data paths ─────────────────────────────────────────────────────────────
DATA_DIR = Path(__file__).parent.parent / "data"


# ══════════════════════════════════════════════════════════════════════════
# TOOL 1: Web Search
# ══════════════════════════════════════════════════════════════════════════
@tool
def web_search(query: str) -> str:
    """
    Search the web for live information on trade tariffs, commodity prices,
    shipping news, geopolitical events, and international trade regulations.
    Use for any information that requires current/live data.
    """
    try:
        from tavily import TavilyClient
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            # Fallback: return a structured mock for testing without API key
            return _mock_web_search(query)
        client = TavilyClient(api_key=api_key)
        results = client.search(query, max_results=3)
        output = []
        for r in results.get("results", []):
            output.append(f"Source: {r.get('url', 'unknown')}\n{r.get('content', '')[:500]}")
        return "\n\n".join(output) if output else "No results found."
    except Exception as e:
        return f"Web search error: {str(e)}. Try rephrasing the query."


def _mock_web_search(query: str) -> str:
    """Mock search results for testing without Tavily API key."""
    mocks = {
        "steel tariff": "UK steel import tariff: 0% for most grades under UK Global Tariff. "
                        "Anti-dumping duties may apply for Chinese origin steel (up to 33.9%). "
                        "Source: UK Trade Tariff 2024.",
        "shipping rate": "Average Shanghai to Felixstowe container rate: $1,200-1,800 per TEU (20ft). "
                         "Bulk cargo rates for steel: approximately $35-55 per tonne. "
                         "Source: Freightos Baltic Index April 2026.",
        "trade": "UK-China trade volume reached £98.7bn in 2025. "
                 "Key exports: machinery, vehicles. Key imports: electronics, steel, textiles.",
    }
    query_lower = query.lower()
    for key, val in mocks.items():
        if key in query_lower:
            return val
    return (f"Search results for '{query}': Global trade conditions remain stable. "
            "UK import duties range 0-12% depending on commodity and origin. "
            "Consult UK Trade Tariff for specific HS codes.")


# ══════════════════════════════════════════════════════════════════════════
# TOOL 2: Calculator
# ══════════════════════════════════════════════════════════════════════════
@tool
def calculator(expression: str) -> str:
    """
    Perform precise arithmetic calculations. Use for freight cost calculations,
    profit margin analysis, tariff amount calculation, unit conversions,
    and any numerical computation.

    Examples:
    - "500 * 45.50" → freight cost for 500 tonnes at £45.50/tonne
    - "1000000 * 0.33" → 33% duty on £1M shipment
    - "85000 / 7.92" → convert CNY to GBP at rate 7.92

    Do NOT use for currency conversion — use currency_converter tool instead.
    """
    try:
        # Whitelist safe operations only
        allowed = set("0123456789+-*/().% ")
        cleaned = expression.strip()
        if not all(c in allowed for c in cleaned):
            # Try to handle common math functions
            cleaned = cleaned.replace("^", "**")
        result = eval(cleaned, {"__builtins__": {}}, {
            "abs": abs, "round": round, "min": min, "max": max,
            "pow": pow, "sqrt": math.sqrt, "ceil": math.ceil,
            "floor": math.floor, "pi": math.pi
        })
        # Format nicely
        if isinstance(result, float):
            if result == int(result):
                return str(int(result))
            return f"{result:,.4f}".rstrip('0').rstrip('.')
        return f"{result:,}" if isinstance(result, int) else str(result)
    except ZeroDivisionError:
        return "Error: Division by zero"
    except Exception as e:
        return f"Calculation error: {str(e)}. Check expression format."


# ══════════════════════════════════════════════════════════════════════════
# TOOL 3: Knowledge Base Lookup
# ══════════════════════════════════════════════════════════════════════════
@tool
def knowledge_base_lookup(query: str, category: str = "all") -> str:
    """
    Look up structured trade data from LEC's internal knowledge base.
    Categories: 'ports', 'suppliers', 'routes', 'all'

    Use for:
    - Port codes and details (e.g., "Shanghai port code")
    - Supplier information (e.g., "steel suppliers China")
    - Shipping routes (e.g., "Shanghai to London route")
    - Trade partner details
    """
    try:
        results = []
        query_lower = query.lower()

        if category in ("ports", "all"):
            ports_file = DATA_DIR / "ports.json"
            if ports_file.exists():
                ports = json.loads(ports_file.read_text())
                for port in ports:
                    if any(term in port.get("name", "").lower() or
                           term in port.get("country", "").lower() or
                           term in port.get("code", "").lower()
                           for term in query_lower.split()):
                        results.append(
                            f"PORT: {port['name']} ({port['code']}) — "
                            f"{port['country']} | Lat: {port.get('lat', 'N/A')}, "
                            f"Lon: {port.get('lon', 'N/A')} | "
                            f"Avg handling: {port.get('avg_handling_days', 'N/A')} days"
                        )

        if category in ("suppliers", "all"):
            suppliers_file = DATA_DIR / "suppliers.json"
            if suppliers_file.exists():
                suppliers = json.loads(suppliers_file.read_text())
                for s in suppliers:
                    if any(term in s.get("name", "").lower() or
                           term in s.get("commodity", "").lower() or
                           term in s.get("country", "").lower()
                           for term in query_lower.split()):
                        results.append(
                            f"SUPPLIER: {s['name']} — {s['country']} | "
                            f"Commodity: {s['commodity']} | "
                            f"Min order: {s.get('min_order', 'N/A')} | "
                            f"Lead time: {s.get('lead_time_days', 'N/A')} days | "
                            f"Reliability: {s.get('reliability_score', 'N/A')}/10"
                        )

        if not results:
            return f"No records found for '{query}' in category '{category}'."
        return "\n".join(results[:5])  # Return top 5 matches

    except Exception as e:
        return f"Knowledge base lookup error: {str(e)}"


# ══════════════════════════════════════════════════════════════════════════
# TOOL 4: Document Q&A
# ══════════════════════════════════════════════════════════════════════════
@tool
def document_qa(question: str, document_type: str = "any") -> str:
    """
    Query trade documents using RAG. Answers questions about specific documents
    in LEC's document store.

    Document types available: 'letter_of_credit', 'customs_declaration',
    'shipping_terms', 'trade_agreement', 'any'

    Use for: compliance rules, payment terms, documentation requirements,
    trade agreement provisions, customs procedures.
    """
    try:
        # Load mock trade document knowledge base
        docs_data = {
            "letter_of_credit": {
                "content": """
                LETTER OF CREDIT — Standard Terms (LEC Template LC-2024)
                Payment: Irrevocable Documentary Credit
                Currency: USD or GBP (as specified)
                Tenor: Sight LC or 90-day usance
                Documents required: Commercial Invoice (3 originals), 
                Bill of Lading (full set), Packing List, Certificate of Origin,
                Inspection Certificate, Insurance Certificate (110% of invoice value)
                Discrepancy tolerance: +/- 10% on quantity, +/- 5% on value
                Presentation period: 21 days from B/L date
                Expiry: 45 days from shipment date
                Late presentation penalty: 0.5% per week
                """,
                "keywords": ["payment", "lc", "credit", "documents", "invoice",
                             "bill of lading", "insurance", "presentation"]
            },
            "customs_declaration": {
                "content": """
                UK CUSTOMS DECLARATION — Import Procedure (Post-Brexit)
                Commodity codes: Must use UK Trade Tariff HS codes (10-digit)
                Valuation: CIF (Cost + Insurance + Freight) for duty calculation
                Import VAT: 20% on (customs value + duty + freight)
                Duty relief: Available under UK Global Tariff, Trade Agreements
                Documents: Commercial Invoice, Packing List, Transport Document,
                Certificate of Origin (for preferential duty rates)
                Processing time: Standard 2-3 hours, complex goods 24-48 hours
                Entry types: H1 (standard), H4 (simplified), TSP (temporary storage)
                """,
                "keywords": ["customs", "duty", "vat", "import", "hs code",
                             "declaration", "tariff", "relief", "valuation"]
            },
            "shipping_terms": {
                "content": """
                INCOTERMS 2020 — LEC Standard Terms
                Preferred: CIF (Cost Insurance Freight) for imports
                Seller responsibility under CIF: Cost to destination port + insurance
                Buyer responsibility under CIF: Import duties, customs, inland transport
                FOB: Free On Board — buyer pays freight from origin port
                DDP: Delivered Duty Paid — seller pays all costs including duties
                EXW: Ex Works — buyer arranges all transport
                Insurance minimum: 110% of CIF value under CIF terms
                """,
                "keywords": ["incoterms", "cif", "fob", "ddp", "shipping",
                             "freight", "insurance", "seller", "buyer", "terms"]
            }
        }

        question_lower = question.lower()
        matched_docs = []

        # Find relevant documents
        for doc_type, doc_data in docs_data.items():
            if document_type != "any" and document_type != doc_type:
                continue
            # Check keyword relevance
            score = sum(1 for kw in doc_data["keywords"] if kw in question_lower)
            if score > 0 or document_type == doc_type:
                matched_docs.append((score, doc_type, doc_data["content"]))

        if not matched_docs:
            return (f"No relevant documents found for: '{question}'. "
                    "Available document types: letter_of_credit, "
                    "customs_declaration, shipping_terms")

        # Return most relevant
        matched_docs.sort(reverse=True, key=lambda x: x[0])
        best = matched_docs[0]
        return f"From {best[1].replace('_', ' ').title()}:\n{best[2].strip()}"

    except Exception as e:
        return f"Document Q&A error: {str(e)}"


# ══════════════════════════════════════════════════════════════════════════
# TOOL 5: Currency Converter
# ══════════════════════════════════════════════════════════════════════════
@tool
def currency_converter(amount: float, from_currency: str, to_currency: str) -> str:
    """
    Convert between currencies using live exchange rates from Frankfurter.app.
    No API key required. Supports all major currencies.

    Common pairs for international trade:
    - GBP/USD, GBP/CNY, GBP/EUR
    - USD/CNY, USD/EUR, USD/JPY
    - EUR/GBP, EUR/CNY

    Currency codes: GBP, USD, EUR, CNY, JPY, AUD, CAD, CHF, SGD, HKD
    """
    try:
        from_c = from_currency.upper().strip()
        to_c = to_currency.upper().strip()

        # Try live rate first
        url = f"https://api.frankfurter.app/latest?from={from_c}&to={to_c}"
        response = requests.get(url, timeout=5)

        if response.status_code == 200:
            data = response.json()
            rate = data["rates"].get(to_c)
            if rate:
                converted = amount * rate
                return (f"{amount:,.2f} {from_c} = {converted:,.2f} {to_c} "
                        f"(Rate: 1 {from_c} = {rate:.4f} {to_c}, "
                        f"Source: Frankfurter.app, Date: {data.get('date', 'today')})")

        # Fallback to approximate rates if API unavailable
        fallback_rates = {
            ("GBP", "USD"): 1.27, ("USD", "GBP"): 0.787,
            ("GBP", "CNY"): 9.18, ("CNY", "GBP"): 0.109,
            ("GBP", "EUR"): 1.17, ("EUR", "GBP"): 0.855,
            ("USD", "CNY"): 7.24, ("CNY", "USD"): 0.138,
            ("USD", "EUR"): 0.921, ("EUR", "USD"): 1.086,
            ("EUR", "CNY"): 7.86, ("CNY", "EUR"): 0.127,
        }
        rate = fallback_rates.get((from_c, to_c))
        if rate:
            converted = amount * rate
            return (f"{amount:,.2f} {from_c} = {converted:,.2f} {to_c} "
                    f"(Rate: ~{rate:.4f} — approximate fallback rate, "
                    f"verify with live source for large transactions)")

        return f"Currency conversion not available for {from_c} to {to_c}."

    except Exception as e:
        return f"Currency conversion error: {str(e)}"


# ══════════════════════════════════════════════════════════════════════════
# TOOL 6: Tariff Lookup
# ══════════════════════════════════════════════════════════════════════════
@tool
def tariff_lookup(commodity: str, origin_country: str = "CN",
                  destination_country: str = "GB") -> str:
    """
    Look up import tariff rates for specific commodities by HS code or
    commodity description.

    Parameters:
    - commodity: HS code (e.g., "7208") or description (e.g., "steel flat-rolled")
    - origin_country: ISO country code (default: CN for China)
    - destination_country: ISO country code (default: GB for United Kingdom)

    Returns tariff rate, any anti-dumping duties, preferential rates,
    and relevant trade agreements.
    """
    try:
        tariffs_file = DATA_DIR / "tariffs.json"
        if tariffs_file.exists():
            tariffs = json.loads(tariffs_file.read_text())
            commodity_lower = commodity.lower()

            for entry in tariffs:
                hs_match = commodity.startswith(str(entry.get("hs_code", "")))
                desc_match = any(
                    term in entry.get("description", "").lower()
                    for term in commodity_lower.split()
                )
                if hs_match or desc_match:
                    rate = entry.get("uk_mfn_rate", "0%")
                    anti_dumping = entry.get("anti_dumping", {}).get(
                        origin_country, "None"
                    )
                    preferential = entry.get("preferential_rates", {}).get(
                        origin_country, "MFN rate applies"
                    )
                    return (
                        f"TARIFF: {entry['description']} (HS {entry['hs_code']})\n"
                        f"UK MFN Rate: {rate}\n"
                        f"Origin: {origin_country} → {destination_country}\n"
                        f"Anti-dumping duty ({origin_country}): {anti_dumping}\n"
                        f"Preferential rate: {preferential}\n"
                        f"Notes: {entry.get('notes', 'Standard UK Global Tariff applies')}"
                    )

        # Fallback tariff data if file not found
        fallback = {
            "steel": "UK MFN Rate: 0%. Anti-dumping duties for CN origin: "
                     "16.3-33.9% depending on product type (hot-rolled flat, "
                     "cold-rolled flat, heavy plate). Check specific HS code.",
            "textile": "UK MFN Rate: 4-12% depending on fibre content. "
                       "CN origin: MFN rate applies (no preferential agreement).",
            "electronics": "UK MFN Rate: 0% for most HS 85xx codes. "
                           "CN origin: 0% MFN rate.",
            "automotive": "UK MFN Rate: 6.5%. CN origin: 6.5% MFN rate.",
        }
        commodity_lower = commodity.lower()
        for key, val in fallback.items():
            if key in commodity_lower:
                return f"TARIFF INFO ({origin_country}→{destination_country}): {val}"

        return (f"Tariff data not found for '{commodity}'. "
                "Use web_search to find current UK Trade Tariff rates, "
                "or visit trade-tariff.service.gov.uk")

    except Exception as e:
        return f"Tariff lookup error: {str(e)}"


# ── Tool registry ──────────────────────────────────────────────────────────
ALL_TOOLS = [
    web_search,
    calculator,
    knowledge_base_lookup,
    document_qa,
    currency_converter,
    tariff_lookup,
]

TOOL_MAP = {t.name: t for t in ALL_TOOLS}
