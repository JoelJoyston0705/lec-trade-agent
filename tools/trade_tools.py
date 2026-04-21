"""
LEC AI Agent — 6 Production Tools
1. web_search         — Tavily live search for trade news, tariffs, geopolitics
2. calculator         — Deterministic arithmetic for freight, margins, totals
3. knowledge_base     — SQLite lookup for ports, suppliers, freight rates
4. document_qa        — RAG over trade documents (Letter of Credit, customs)
5. currency_converter — Live FX rates via Frankfurter API (free, no key)
6. hs_tariff_lookup   — HS code tariff lookup from SQLite
"""

import os
import re
import json
import math
import sqlite3
import httpx
from typing import Optional
from langchain_core.tools import tool
from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("DB_PATH", "data/lec_trade.db")


# ── Tool 1: Web Search ────────────────────────────────────────────────────
@tool
def web_search(query: str) -> str:
    """
    Search the web for current trade news, tariff updates, geopolitical events,
    commodity prices, shipping disruptions, and regulatory changes.
    Use for any question requiring up-to-date external information.
    """
    try:
        from tavily import Tavily
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            return _mock_web_search(query)
        client = Tavily(api_key=api_key)
        results = client.search(query=query, max_results=3)
        if not results or "results" not in results:
            return _mock_web_search(query)
        output = []
        for r in results["results"][:3]:
            output.append(f"Source: {r.get('url', 'unknown')}\n{r.get('content', '')[:400]}")
        return "\n\n---\n\n".join(output)
    except Exception as e:
        return _mock_web_search(query)


def _mock_web_search(query: str) -> str:
    """Fallback mock search when Tavily is unavailable."""
    q = query.lower()
    if "tariff" in q or "duty" in q:
        return (
            "UK Global Tariff 2024: Steel products (HS 7208) — 0% for most origins. "
            "Copper (HS 7403) — 0%. Textiles — 12% average. Electronics — 0% under ITA. "
            "Post-Brexit UK has maintained zero tariffs on most industrial raw materials. "
            "Source: HMRC Trade Tariff Tool (mock data)"
        )
    if "freight" in q or "shipping" in q or "rate" in q:
        return (
            "Current spot freight rates (April 2026): Shanghai-UK route ~$85-95/TEU premium. "
            "Suez Canal operating normally. Red Sea diversions adding ~$300/TEU surcharge "
            "on some routes. Bulk dry index stable at 1,850 BDI. "
            "Source: Drewry World Container Index (mock data)"
        )
    if "copper" in q or "steel" in q or "commodity" in q:
        return (
            "LME Copper spot: $9,250/tonne (April 2026). "
            "Steel HRC China export: $580/tonne FOB. "
            "Aluminium LME: $2,380/tonne. Nickel LME: $18,200/tonne. "
            "Iron ore CFR China: $105/tonne. "
            "Source: London Metal Exchange (mock data)"
        )
    if "china" in q or "uk trade" in q or "bilateral" in q:
        return (
            "UK-China bilateral trade reached £97.4bn in 2024. "
            "UK imports from China: £63.2bn (machinery, electronics, textiles). "
            "UK exports to China: £34.2bn (financial services, cars, pharmaceuticals). "
            "No UK-China FTA currently in place; WTO MFN tariffs apply. "
            "Source: ONS UK Trade Statistics (mock data)"
        )
    return (
        f"Search results for '{query}': "
        "International trade conditions remain broadly stable in Q2 2026. "
        "Global supply chains recovering from recent disruptions. "
        "UK maintains active trade relationships across Asia-Pacific, Middle East and Americas. "
        "Source: General trade intelligence (mock data)"
    )


# ── Tool 2: Calculator ────────────────────────────────────────────────────
@tool
def calculator(expression: str) -> str:
    """
    Perform precise arithmetic calculations for trade operations.
    Examples: freight costs, tariff amounts, profit margins, unit conversions,
    total landed costs, currency arithmetic.
    Input: a valid mathematical expression string like '500 * 85 + 500 * 0.12 * 650'
    Returns: the numeric result with explanation.
    """
    try:
        # Strip any markdown or explanatory text, keep math
        clean = re.sub(r"[^0-9+\-*/().\s]", "", expression.strip())
        if not clean:
            return "Error: No valid mathematical expression found. Please provide numbers and operators only."
        # Safe eval with math functions
        allowed = {k: v for k, v in math.__dict__.items() if not k.startswith("_")}
        result = eval(clean, {"__builtins__": {}}, allowed)
        return f"Result: {result:,.4f}\nExpression evaluated: {clean}"
    except ZeroDivisionError:
        return "Error: Division by zero."
    except Exception as e:
        return f"Calculator error: {str(e)}. Expression received: '{expression}'"


# ── Tool 3: Knowledge Base Lookup ─────────────────────────────────────────
@tool
def knowledge_base_lookup(query: str, table: str = "ports") -> str:
    """
    Look up structured trade data from the LEC knowledge base.
    Tables available:
    - 'ports': global port directory with codes, locations, capacity
    - 'suppliers': supplier directory with commodities, prices, lead times
    - 'freight_rates': shipping cost estimates between port pairs
    Use this to find port codes, supplier details, or freight estimates.
    Query examples: 'Shanghai', 'copper suppliers', 'Shanghai to London freight'
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        q = query.lower().strip()

        # Auto-detect table from query if not specified
        if "supplier" in q or "vendor" in q or "manufacturer" in q:
            table = "suppliers"
        elif "freight" in q or "shipping rate" in q or "route" in q:
            table = "freight_rates"
        elif "tariff" in q or "hs code" in q or "duty" in q:
            table = "hs_tariffs"

        if table == "ports":
            c.execute("""
                SELECT code, name, country, region, annual_teu_millions
                FROM ports
                WHERE LOWER(name) LIKE ? OR LOWER(country) LIKE ?
                   OR LOWER(code) LIKE ? OR LOWER(region) LIKE ?
                LIMIT 5
            """, (f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"))
            rows = c.fetchall()
            if not rows:
                # Return all ports for the region
                c.execute("SELECT code, name, country FROM ports LIMIT 10")
                rows = c.fetchall()
            results = [dict(r) for r in rows]

        elif table == "suppliers":
            c.execute("""
                SELECT name, country, commodity, port_code,
                       min_order_tonnes, price_usd_per_tonne,
                       lead_time_days, reliability_score
                FROM suppliers
                WHERE LOWER(commodity) LIKE ? OR LOWER(country) LIKE ?
                   OR LOWER(name) LIKE ?
                LIMIT 5
            """, (f"%{q}%", f"%{q}%", f"%{q}%"))
            rows = c.fetchall()
            results = [dict(r) for r in rows]

        elif table == "freight_rates":
            # Extract port codes from query
            c.execute("""
                SELECT fr.origin_port, p1.name as origin_name,
                       fr.dest_port, p2.name as dest_name,
                       fr.commodity_type, fr.rate_usd_per_tonne,
                       fr.transit_days, fr.notes
                FROM freight_rates fr
                LEFT JOIN ports p1 ON fr.origin_port = p1.code
                LEFT JOIN ports p2 ON fr.dest_port = p2.code
                WHERE LOWER(p1.name) LIKE ? OR LOWER(p2.name) LIKE ?
                   OR LOWER(fr.origin_port) LIKE ? OR LOWER(fr.dest_port) LIKE ?
                   OR LOWER(fr.commodity_type) LIKE ?
                LIMIT 5
            """, (f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%", f"%{q}%"))
            rows = c.fetchall()
            results = [dict(r) for r in rows]

        elif table == "hs_tariffs":
            c.execute("""
                SELECT hs_code, description, commodity,
                       uk_tariff_pct, eu_tariff_pct, us_tariff_pct, notes
                FROM hs_tariffs
                WHERE LOWER(commodity) LIKE ? OR LOWER(description) LIKE ?
                   OR hs_code LIKE ?
                LIMIT 5
            """, (f"%{q}%", f"%{q}%", f"%{q}%"))
            rows = c.fetchall()
            results = [dict(r) for r in rows]

        else:
            return f"Unknown table: '{table}'. Available: ports, suppliers, freight_rates, hs_tariffs"

        conn.close()

        if not results:
            return f"No results found in '{table}' for query: '{query}'"

        return json.dumps(results, indent=2)

    except Exception as e:
        return f"Knowledge base error: {str(e)}"


# ── Tool 4: Document Q&A ──────────────────────────────────────────────────
@tool
def document_qa(question: str, document_type: str = "letter_of_credit") -> str:
    """
    Answer questions about trade documents: Letters of Credit, Customs Declarations,
    Bills of Lading, Certificates of Origin, and Trade Finance documents.
    document_type options: 'letter_of_credit', 'customs_declaration', 'bill_of_lading',
                           'certificate_of_origin', 'trade_finance'
    Use this to extract compliance rules, payment terms, documentation requirements.
    """
    docs = {
        "letter_of_credit": """
IRREVOCABLE DOCUMENTARY LETTER OF CREDIT — LEC TRADE DOCUMENT (MOCK)
Issuing Bank: HSBC London | Beneficiary: Shanghai Steel Corp | Amount: USD 1,500,000
Payment Terms: At sight — documents must be presented within 21 days of B/L date
Required Documents:
  1. Commercial Invoice (3 originals) — must match LC amount exactly
  2. Bill of Lading — Full set of 3/3 originals, marked 'freight prepaid'
  3. Packing List — detailed with net/gross weights
  4. Certificate of Origin — issued by China Council for Promotion of Int'l Trade
  5. Insurance Certificate — minimum 110% of invoice value, all-risk coverage
  6. SGS Inspection Certificate — pre-shipment quality inspection required
Compliance Rules:
  - No partial shipments permitted
  - Transshipment allowed via Singapore only
  - Latest shipment date: 30 June 2026
  - Documents must not show discrepancies — bank may reject on any inconsistency
  - UCP 600 rules apply
Penalties: Discrepant documents may result in payment refusal or 0.15% amendment fee.
        """,
        "customs_declaration": """
UK IMPORT CUSTOMS DECLARATION REQUIREMENTS (MOCK — HMRC GUIDANCE)
Entry Type: H1 Full Import Declaration (goods >£135 value)
Required Information:
  1. EORI Number — Economic Operator Registration and Identification
  2. Commodity Code (10-digit HS code)
  3. Customs Value — transaction value + freight + insurance (CIF basis)
  4. Country of Origin — for tariff preference calculation
  5. Import Procedure Code — e.g., 4000 (release to free circulation)
  6. Supervising Office — HMRC port of entry
Duty Calculation: CIF Value × Tariff Rate % = Customs Duty
VAT: (CIF Value + Customs Duty) × 20% = Import VAT (recoverable for VAT-registered businesses)
Additional Requirements:
  - Sanitary/phytosanitary certificate for agricultural goods
  - REACH compliance for chemical imports
  - CE marking for consumer goods
  - ATA Carnet for temporary imports
Processing Time: Standard clearance 2-4 hours. Examination: up to 48 hours.
        """,
        "bill_of_lading": """
BILL OF LADING — KEY TERMS AND CONDITIONS (MOCK)
Function: Title document for cargo — transfer of B/L transfers ownership
Types:
  - Straight B/L: Non-negotiable, consigned directly to named party
  - Order B/L: Negotiable, endorsed to transfer title
  - Sea Waybill: Non-negotiable, used for trusted counterparties
Key Fields:
  - Shipper, Consignee, Notify Party
  - Port of Loading, Port of Discharge
  - Description of Goods, HS Code, Weight, Volume
  - Freight Terms: Prepaid / Collect
  - Number of Originals issued (typically 3/3)
Incoterms Relationship:
  - FOB: Buyer arranges freight, B/L shows freight collect
  - CIF/CFR: Seller arranges freight, B/L shows freight prepaid
  - DDP: Seller responsible for all costs including duty
Important: Original B/L must be surrendered at destination to release cargo.
Telex Release available for trusted parties to avoid courier delays.
        """,
        "certificate_of_origin": """
CERTIFICATE OF ORIGIN — LEC TRADE GUIDANCE (MOCK)
Purpose: Proves where goods were manufactured for tariff preference eligibility
Types:
  - Form A (GSP): For developing country exports to UK/EU — reduced tariffs
  - EUR.1: UK-EU trade — proves originating status for 0% tariff under TCA
  - China CCPIT Certificate: For China-origin goods
  - Arab-British Chamber: For Middle East origin
UK Rules of Origin (Post-Brexit):
  - Goods must undergo 'sufficient processing' in exporting country
  - For most manufactured goods: 45-55% UK content required for UK origin
  - Cumulation: UK and EU inputs can be combined for origin calculation
  - Self-certification available for exporters with REX (Registered Exporter) status
Verification: HMRC may request supporting evidence — keep manufacturing records 4 years.
        """,
        "trade_finance": """
TRADE FINANCE INSTRUMENTS — LEC REFERENCE GUIDE (MOCK)
1. Letter of Credit (L/C): Bank guarantee of payment on document presentation
   - Most secure for seller — bank takes credit risk, not buyer
   - Cost: 0.5-2% of transaction value + amendment fees
2. Documentary Collection (D/P / D/A):
   - D/P (Documents against Payment): Buyer pays to receive documents
   - D/A (Documents against Acceptance): Buyer accepts bill of exchange (credit risk)
   - Lower cost than L/C but less secure
3. Open Account: Goods shipped before payment — highest risk for seller
   - Mitigated by export credit insurance (UKEF — UK Export Finance)
4. Bank Guarantee / Standby L/C: Performance security
5. Supply Chain Finance: Buyer-approved invoice discounting
UKEF Support: UK Export Finance can guarantee up to 80% of contract value for UK exporters.
Typical Trade Finance Costs: L/C confirmation 0.5-1.5% pa. Discounting: SOFR + 1.5-3.5%.
        """
    }

    doc_type = document_type.lower().replace(" ", "_").replace("-", "_")
    if doc_type not in docs:
        doc_type = "letter_of_credit"

    content = docs[doc_type]
    q = question.lower()

    # Simple keyword extraction for relevant sections
    lines = content.strip().split("\n")
    relevant = []
    for line in lines:
        line_lower = line.lower()
        if any(word in line_lower for word in q.split() if len(word) > 3):
            relevant.append(line.strip())

    if relevant:
        answer = f"From {doc_type.replace('_', ' ').title()}:\n" + "\n".join(relevant[:10])
    else:
        answer = f"From {doc_type.replace('_', ' ').title()} (full document):\n{content[:800]}"

    return answer


# ── Tool 5: Currency Converter ────────────────────────────────────────────
@tool
def currency_converter(amount: float, from_currency: str, to_currency: str) -> str:
    """
    Convert between currencies using live exchange rates from Frankfurter API.
    Supports all major currencies: GBP, USD, EUR, CNY, JPY, AUD, CAD, AED, INR, SGD, etc.
    Examples: convert 1000000 USD to GBP, convert 500 CNY to USD
    """
    try:
        from_c = from_currency.upper().strip()
        to_c = to_currency.upper().strip()

        if from_c == to_c:
            return f"{amount:,.2f} {from_c} = {amount:,.2f} {to_c} (same currency)"

        url = f"https://api.frankfurter.app/latest?amount={amount}&from={from_c}&to={to_c}"
        response = httpx.get(url, timeout=5.0)

        if response.status_code == 200:
            data = response.json()
            converted = data["rates"].get(to_c)
            rate = converted / amount if amount else 0
            if converted:
                return (
                    f"{amount:,.2f} {from_c} = {converted:,.2f} {to_c}\n"
                    f"Exchange rate: 1 {from_c} = {rate:.6f} {to_c}\n"
                    f"Source: Frankfurter API (live rates)"
                )

        # Fallback to approximate rates if API fails
        return _mock_currency_convert(amount, from_c, to_c)

    except Exception as e:
        return _mock_currency_convert(amount, from_currency.upper(), to_currency.upper())


def _mock_currency_convert(amount: float, from_c: str, to_c: str) -> str:
    """Fallback with approximate rates when API is unavailable."""
    # Approximate rates to USD (April 2026 estimates)
    rates_to_usd = {
        "GBP": 1.27, "EUR": 1.08, "CNY": 0.138, "JPY": 0.0067,
        "AUD": 0.65, "CAD": 0.74, "AED": 0.272, "INR": 0.012,
        "SGD": 0.74, "HKD": 0.128, "KRW": 0.00075, "BRL": 0.20,
        "USD": 1.0, "CHF": 1.13, "SEK": 0.096, "NOK": 0.095,
    }
    from_rate = rates_to_usd.get(from_c, 1.0)
    to_rate = rates_to_usd.get(to_c, 1.0)
    amount_usd = amount * from_rate
    converted = amount_usd / to_rate
    exchange_rate = from_rate / to_rate
    return (
        f"{amount:,.2f} {from_c} ≈ {converted:,.2f} {to_c}\n"
        f"Approximate rate: 1 {from_c} ≈ {exchange_rate:.6f} {to_c}\n"
        f"Source: Approximate rates (live API unavailable)"
    )


# ── Tool 6: HS Tariff Code Lookup ─────────────────────────────────────────
@tool
def hs_tariff_lookup(commodity: str, destination: str = "UK") -> str:
    """
    Look up Harmonised System (HS) tariff codes and import duty rates for commodities.
    Returns applicable tariff percentages for UK, EU, and US markets.
    Use for calculating customs duty on imports.
    Examples: 'copper', 'steel', 'textiles', 'electronics', 'chemicals'
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        q = commodity.lower().strip()

        c.execute("""
            SELECT hs_code, description, commodity,
                   uk_tariff_pct, eu_tariff_pct, us_tariff_pct, notes
            FROM hs_tariffs
            WHERE LOWER(commodity) LIKE ? OR LOWER(description) LIKE ?
            LIMIT 5
        """, (f"%{q}%", f"%{q}%"))

        rows = c.fetchall()
        conn.close()

        if not rows:
            return (
                f"No HS code found for '{commodity}'. "
                "Try: steel, copper, aluminium, nickel, textiles, chemicals, electronics, automotive."
            )

        dest = destination.upper()
        results = []
        for row in rows:
            r = dict(row)
            if dest == "UK":
                tariff = r["uk_tariff_pct"]
            elif dest in ("EU", "EUROPE"):
                tariff = r["eu_tariff_pct"]
            elif dest in ("US", "USA", "UNITED STATES"):
                tariff = r["us_tariff_pct"]
            else:
                tariff = r["uk_tariff_pct"]

            results.append(
                f"HS Code: {r['hs_code']} — {r['description']}\n"
                f"Commodity: {r['commodity']}\n"
                f"{dest} Import Tariff: {tariff}%\n"
                f"(UK: {r['uk_tariff_pct']}% | EU: {r['eu_tariff_pct']}% | US: {r['us_tariff_pct']}%)\n"
                f"Note: {r['notes']}"
            )

        return "\n\n".join(results)

    except Exception as e:
        return f"HS tariff lookup error: {str(e)}"


# ── Tool Registry ──────────────────────────────────────────────────────────
ALL_TOOLS = [
    web_search,
    calculator,
    knowledge_base_lookup,
    document_qa,
    currency_converter,
    hs_tariff_lookup,
]

TOOL_MAP = {t.name: t for t in ALL_TOOLS}


if __name__ == "__main__":
    # Quick smoke test
    print("=== Tool Smoke Tests ===\n")

    print("1. Calculator:")
    print(calculator.invoke({"expression": "500 * 85 + 500 * 650 * 0.0"}))

    print("\n2. Knowledge Base — Ports:")
    print(knowledge_base_lookup.invoke({"query": "Shanghai", "table": "ports"}))

    print("\n3. Knowledge Base — Freight:")
    print(knowledge_base_lookup.invoke({"query": "Shanghai London freight", "table": "freight_rates"}))

    print("\n4. HS Tariff Lookup:")
    print(hs_tariff_lookup.invoke({"commodity": "copper", "destination": "UK"}))

    print("\n5. Currency Converter:")
    print(currency_converter.invoke({"amount": 1000000, "from_currency": "USD", "to_currency": "GBP"}))

    print("\n6. Document QA:")
    print(document_qa.invoke({"question": "payment terms", "document_type": "letter_of_credit"}))
