"""Tool 3: Knowledge Base Lookup — structured trade data (ports, suppliers, routes)."""
from langchain_core.tools import tool
import json

# Mock structured trade knowledge base
PORTS_DB = {
    "CNSHA": {"name": "Port of Shanghai", "country": "China", "type": "Container/Bulk", "handling_capacity_teu": 47300000, "avg_dwell_days": 3.2},
    "GBFXT": {"name": "Port of Felixstowe", "country": "UK", "type": "Container", "handling_capacity_teu": 4000000, "avg_dwell_days": 2.1},
    "GBSOU": {"name": "Port of Southampton", "country": "UK", "type": "Container/RoRo", "handling_capacity_teu": 2100000, "avg_dwell_days": 1.8},
    "NLRTM": {"name": "Port of Rotterdam", "country": "Netherlands", "type": "Container/Bulk/Liquid", "handling_capacity_teu": 15300000, "avg_dwell_days": 2.5},
    "DEHAM": {"name": "Port of Hamburg", "country": "Germany", "type": "Container", "handling_capacity_teu": 8700000, "avg_dwell_days": 2.9},
    "SGSIN": {"name": "Port of Singapore", "country": "Singapore", "type": "Container/Bulk", "handling_capacity_teu": 37200000, "avg_dwell_days": 1.5},
    "HKHKG": {"name": "Port of Hong Kong", "country": "Hong Kong", "type": "Container", "handling_capacity_teu": 18000000, "avg_dwell_days": 2.0},
    "AEDXB": {"name": "Port of Dubai (Jebel Ali)", "country": "UAE", "type": "Container", "handling_capacity_teu": 14000000, "avg_dwell_days": 2.3},
}

SHIPPING_ROUTES_DB = {
    "CNSHA-GBFXT": {"transit_days": 32, "distance_nm": 11800, "typical_rate_usd_per_teu": 3000, "bulk_rate_usd_per_tonne": 22},
    "CNSHA-NLRTM": {"transit_days": 28, "distance_nm": 10800, "typical_rate_usd_per_teu": 2800, "bulk_rate_usd_per_tonne": 20},
    "CNSHA-SGSIN": {"transit_days": 5, "distance_nm": 2500, "typical_rate_usd_per_teu": 450, "bulk_rate_usd_per_tonne": 8},
    "HKHKG-GBFXT": {"transit_days": 30, "distance_nm": 11200, "typical_rate_usd_per_teu": 2900, "bulk_rate_usd_per_tonne": 21},
    "AEDXB-GBFXT": {"transit_days": 18, "distance_nm": 6400, "typical_rate_usd_per_teu": 1800, "bulk_rate_usd_per_tonne": 14},
}

SUPPLIERS_DB = {
    "baosteel": {"full_name": "Baosteel Group Corporation", "country": "China", "speciality": "Steel, Iron Products", "min_order_tonnes": 500, "lead_time_days": 45},
    "sinopec": {"full_name": "Sinopec Corp", "country": "China", "speciality": "Petrochemicals, Plastics", "min_order_tonnes": 100, "lead_time_days": 30},
    "haier": {"full_name": "Haier Group", "country": "China", "speciality": "Electronics, Appliances", "min_order_units": 1000, "lead_time_days": 21},
    "zara_textiles": {"full_name": "Guangzhou Textile Group", "country": "China", "speciality": "Textiles, Garments", "min_order_units": 5000, "lead_time_days": 28},
    "tata_steel": {"full_name": "Tata Steel UK", "country": "UK/India", "speciality": "Steel Products", "min_order_tonnes": 100, "lead_time_days": 14},
}


@tool
def knowledge_base_tool(query: str) -> str:
    """
    Look up structured trade knowledge: port information, shipping routes,
    supplier directories, and logistics data.
    
    Use for queries like:
    - "port details for Shanghai" or "CNSHA port"
    - "shipping route from Shanghai to Felixstowe"
    - "supplier for steel in China"
    - "transit time from Hong Kong to UK"
    
    Input: a natural language query about ports, routes, or suppliers.
    """
    query_lower = query.lower()
    results = []

    # Port lookup
    for code, data in PORTS_DB.items():
        if (code.lower() in query_lower or
            data["name"].lower() in query_lower or
            any(word in data["name"].lower() for word in query_lower.split() if len(word) > 3)):
            results.append(f"PORT [{code}]: {data['name']} ({data['country']})\n"
                         f"  Type: {data['type']}\n"
                         f"  Annual capacity: {data['handling_capacity_teu']:,} TEU\n"
                         f"  Average cargo dwell: {data['avg_dwell_days']} days")

    # Route lookup
    for route, data in SHIPPING_ROUTES_DB.items():
        origin, dest = route.split("-")
        origin_name = PORTS_DB.get(origin, {}).get("name", origin).lower()
        dest_name = PORTS_DB.get(dest, {}).get("name", dest).lower()
        if (origin.lower() in query_lower or dest.lower() in query_lower or
            any(w in origin_name for w in query_lower.split() if len(w) > 3) or
            any(w in dest_name for w in query_lower.split() if len(w) > 3)):
            results.append(f"ROUTE [{route}]: {PORTS_DB.get(origin,{}).get('name',origin)} → {PORTS_DB.get(dest,{}).get('name',dest)}\n"
                         f"  Transit time: {data['transit_days']} days\n"
                         f"  Distance: {data['distance_nm']:,} nautical miles\n"
                         f"  Container rate: ${data['typical_rate_usd_per_teu']:,}/TEU\n"
                         f"  Bulk rate: ${data['bulk_rate_usd_per_tonne']}/tonne")

    # Supplier lookup
    for key, data in SUPPLIERS_DB.items():
        if (key in query_lower or
            data["full_name"].lower() in query_lower or
            data["speciality"].lower() in query_lower or
            any(w in data["speciality"].lower() for w in query_lower.split() if len(w) > 4)):
            min_order = (f"{data.get('min_order_tonnes','N/A')} tonnes"
                        if 'min_order_tonnes' in data
                        else f"{data.get('min_order_units','N/A')} units")
            results.append(f"SUPPLIER [{key}]: {data['full_name']} ({data['country']})\n"
                         f"  Speciality: {data['speciality']}\n"
                         f"  Minimum order: {min_order}\n"
                         f"  Lead time: {data['lead_time_days']} days")

    if results:
        return "\n\n".join(results)
    return (f"No exact match found for '{query}' in knowledge base. "
            f"Available ports: {', '.join(PORTS_DB.keys())}. "
            f"Available routes: {', '.join(SHIPPING_ROUTES_DB.keys())}. "
            f"Available suppliers: {', '.join(SUPPLIERS_DB.keys())}.")
