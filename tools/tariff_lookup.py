"""Tool 6: Tariff & HS Code Lookup — UK trade tariff data."""
from langchain_core.tools import tool

# Mock UK Trade Tariff data (Harmonised System codes)
TARIFF_DB = {
    # Steel products
    "7208": {"description": "Flat-rolled products of iron/non-alloy steel, width ≥600mm, hot-rolled", "base_rate_pct": 0.0, "anti_dumping_china_pct": 33.4, "safeguard_quota": True, "vat_pct": 20},
    "7209": {"description": "Flat-rolled products of iron/non-alloy steel, width ≥600mm, cold-rolled", "base_rate_pct": 0.0, "anti_dumping_china_pct": 24.8, "safeguard_quota": True, "vat_pct": 20},
    "7210": {"description": "Flat-rolled products of iron/non-alloy steel, width ≥600mm, clad/plated/coated", "base_rate_pct": 0.0, "anti_dumping_china_pct": 28.1, "safeguard_quota": True, "vat_pct": 20},
    "7225": {"description": "Flat-rolled products of other alloy steel, width ≥600mm", "base_rate_pct": 0.0, "anti_dumping_china_pct": 22.5, "safeguard_quota": True, "vat_pct": 20},
    # Textiles
    "6109": {"description": "T-shirts, singlets and other vests, knitted or crocheted", "base_rate_pct": 12.0, "anti_dumping_china_pct": 0.0, "safeguard_quota": False, "vat_pct": 20},
    "6203": {"description": "Men's suits, jackets, trousers, bib-and-brace overalls", "base_rate_pct": 12.0, "anti_dumping_china_pct": 0.0, "safeguard_quota": False, "vat_pct": 20},
    "5208": {"description": "Woven fabrics of cotton, ≥85% cotton, ≤200g/m2", "base_rate_pct": 8.0, "anti_dumping_china_pct": 0.0, "safeguard_quota": False, "vat_pct": 20},
    # Electronics
    "8471": {"description": "Automatic data processing machines and units thereof", "base_rate_pct": 0.0, "anti_dumping_china_pct": 0.0, "safeguard_quota": False, "vat_pct": 20},
    "8517": {"description": "Telephone sets, smartphones, communication apparatus", "base_rate_pct": 0.0, "anti_dumping_china_pct": 0.0, "safeguard_quota": False, "vat_pct": 20},
    # Chemicals
    "2902": {"description": "Cyclic hydrocarbons (petrochemicals)", "base_rate_pct": 3.5, "anti_dumping_china_pct": 0.0, "safeguard_quota": False, "vat_pct": 20},
    "3901": {"description": "Polymers of ethylene (plastics)", "base_rate_pct": 4.0, "anti_dumping_china_pct": 0.0, "safeguard_quota": False, "vat_pct": 20},
}

COMMODITY_TO_HS = {
    "steel": ["7208", "7209", "7210"],
    "hot-rolled steel": ["7208"],
    "cold-rolled steel": ["7209"],
    "alloy steel": ["7225"],
    "t-shirt": ["6109"],
    "garment": ["6109", "6203"],
    "textile": ["6109", "6203", "5208"],
    "clothing": ["6109", "6203"],
    "fabric": ["5208"],
    "electronics": ["8471", "8517"],
    "computer": ["8471"],
    "laptop": ["8471"],
    "phone": ["8517"],
    "smartphone": ["8517"],
    "chemical": ["2902", "3901"],
    "plastic": ["3901"],
    "petrochemical": ["2902"],
}


@tool
def tariff_lookup_tool(commodity: str) -> str:
    """
    Look up UK import tariff rates and HS codes for commodities.
    Returns base tariff rate, anti-dumping duties (China-origin), 
    safeguard quota status, and VAT rate.
    
    Use for:
    - Finding applicable import duties for goods from China
    - Checking if anti-dumping duties apply
    - Verifying safeguard quota requirements
    - Calculating total landed cost including all duties
    
    Args:
        commodity: name of the commodity (e.g., "steel", "textiles", "electronics")
    
    Returns tariff rates and compliance requirements.
    """
    commodity_lower = commodity.lower().strip()
    
    # Find matching HS codes
    matched_hs = []
    for keyword, hs_codes in COMMODITY_TO_HS.items():
        if keyword in commodity_lower or commodity_lower in keyword:
            matched_hs.extend(hs_codes)
    
    # Direct HS code lookup
    if commodity_lower in TARIFF_DB or commodity.upper() in TARIFF_DB:
        matched_hs.append(commodity_lower if commodity_lower in TARIFF_DB else commodity.upper())
    
    matched_hs = list(dict.fromkeys(matched_hs))  # deduplicate preserving order
    
    if not matched_hs:
        available = ", ".join(sorted(COMMODITY_TO_HS.keys()))
        return (f"No tariff data found for '{commodity}'. "
                f"Available commodities: {available}. "
                f"You can also search by HS code directly.")
    
    results = []
    for hs in matched_hs[:3]:  # limit to top 3
        if hs in TARIFF_DB:
            data = TARIFF_DB[hs]
            anti_dumping_note = (f"\n  ⚠️  Anti-dumping duty (China-origin): {data['anti_dumping_china_pct']}%"
                               if data['anti_dumping_china_pct'] > 0 else "")
            safeguard_note = ("\n  ⚠️  Subject to UK steel safeguard quota — check TRQ status"
                            if data['safeguard_quota'] else "")
            
            total_duty_china = data['base_rate_pct'] + data['anti_dumping_china_pct']
            
            results.append(
                f"HS CODE {hs}: {data['description']}\n"
                f"  Base import duty: {data['base_rate_pct']}%\n"
                f"  Import VAT: {data['vat_pct']}%"
                f"{anti_dumping_note}"
                f"{safeguard_note}\n"
                f"  Total duty rate (China-origin): {total_duty_china}%\n"
                f"  Note: Import VAT is charged on (CIF value + duty)"
            )
    
    return "\n\n".join(results) if results else f"Tariff data not available for HS code(s): {matched_hs}"
