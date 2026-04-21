import json
from pathlib import Path

DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)

# ── Ports ──────────────────────────────────────────────────────────────────
ports = [
    {"name": "Shanghai", "code": "CNSHA", "country": "China",
     "lat": 31.23, "lon": 121.47, "avg_handling_days": 3,
     "annual_teu": 47300000, "notes": "World's busiest container port"},
    {"name": "Felixstowe", "code": "GBFXT", "country": "United Kingdom",
     "lat": 51.96, "lon": 1.35, "avg_handling_days": 2,
     "annual_teu": 4000000, "notes": "UK's largest container port"},
    {"name": "London Gateway", "code": "GBLON", "country": "United Kingdom",
     "lat": 51.50, "lon": 0.48, "avg_handling_days": 1,
     "annual_teu": 1500000, "notes": "Deep-water port, close to London"},
    {"name": "Rotterdam", "code": "NLRTM", "country": "Netherlands",
     "lat": 51.90, "lon": 4.48, "avg_handling_days": 2,
     "annual_teu": 14800000, "notes": "Europe's largest port, major transshipment hub"},
    {"name": "Hamburg", "code": "DEHAM", "country": "Germany",
     "lat": 53.55, "lon": 9.99, "avg_handling_days": 2,
     "annual_teu": 8700000, "notes": "Germany's largest port"},
    {"name": "Shenzhen (Yantian)", "code": "CNSZX", "country": "China",
     "lat": 22.55, "lon": 114.26, "avg_handling_days": 2,
     "annual_teu": 28770000, "notes": "South China manufacturing hub"},
    {"name": "Singapore", "code": "SGSIN", "country": "Singapore",
     "lat": 1.29, "lon": 103.85, "avg_handling_days": 1,
     "annual_teu": 37400000, "notes": "Major transshipment hub, Southeast Asia"},
    {"name": "Dubai (Jebel Ali)", "code": "AEJEA", "country": "UAE",
     "lat": 24.97, "lon": 55.07, "avg_handling_days": 2,
     "annual_teu": 14500000, "notes": "Middle East hub, gateway to Gulf markets"},
    {"name": "Mumbai (JNPT)", "code": "INJNP", "country": "India",
     "lat": 18.95, "lon": 72.95, "avg_handling_days": 4,
     "annual_teu": 6000000, "notes": "India's largest container port"},
    {"name": "Tianjin", "code": "CNTSN", "country": "China",
     "lat": 39.02, "lon": 117.71, "avg_handling_days": 3,
     "annual_teu": 21000000, "notes": "Gateway port for Beijing and North China"},
]

# ── Suppliers ──────────────────────────────────────────────────────────────
suppliers = [
    {"name": "Baosteel Group", "country": "China", "commodity": "steel",
     "min_order": "500 tonnes", "lead_time_days": 45,
     "reliability_score": 8.5, "certifications": ["ISO 9001", "ISO 14001"],
     "payment_terms": "LC at sight or T/T 30 days", "port": "CNSHA"},
    {"name": "HBIS Group", "country": "China", "commodity": "steel",
     "min_order": "1000 tonnes", "lead_time_days": 60,
     "reliability_score": 8.2, "certifications": ["ISO 9001"],
     "payment_terms": "LC 90 days", "port": "CNTSN"},
    {"name": "Jiangsu Shagang", "country": "China", "commodity": "steel wire rod",
     "min_order": "200 tonnes", "lead_time_days": 30,
     "reliability_score": 7.9, "certifications": ["ISO 9001"],
     "payment_terms": "T/T 50% advance", "port": "CNSHA"},
    {"name": "Zhejiang Textiles Co", "country": "China", "commodity": "textiles",
     "min_order": "5000 metres", "lead_time_days": 21,
     "reliability_score": 8.0, "certifications": ["OEKO-TEX", "ISO 9001"],
     "payment_terms": "LC at sight", "port": "CNSHA"},
    {"name": "Tata Steel Europe", "country": "United Kingdom", "commodity": "steel",
     "min_order": "100 tonnes", "lead_time_days": 14,
     "reliability_score": 9.1, "certifications": ["ISO 9001", "CE Mark"],
     "payment_terms": "Net 30 days", "port": "GBFXT"},
    {"name": "Reliance Industries", "country": "India", "commodity": "petrochemicals",
     "min_order": "50 tonnes", "lead_time_days": 35,
     "reliability_score": 8.7, "certifications": ["ISO 9001", "ISO 14001"],
     "payment_terms": "LC at sight", "port": "INJNP"},
    {"name": "Emirates Steel", "country": "UAE", "commodity": "steel rebar",
     "min_order": "500 tonnes", "lead_time_days": 25,
     "reliability_score": 8.3, "certifications": ["ISO 9001", "CE Mark"],
     "payment_terms": "LC 60 days", "port": "AEJEA"},
]

# ── Tariffs ────────────────────────────────────────────────────────────────
tariffs = [
    {
        "hs_code": "7208",
        "description": "steel flat-rolled hot-rolled",
        "uk_mfn_rate": "0%",
        "anti_dumping": {"CN": "17.2% (definitive measure)", "IN": "None", "UA": "None"},
        "preferential_rates": {"CN": "MFN rate + AD duty", "JP": "0%"},
        "notes": "UK Trade Remedy: Anti-dumping measures in force for Chinese origin"
    },
    {
        "hs_code": "7209",
        "description": "steel flat-rolled cold-rolled",
        "uk_mfn_rate": "0%",
        "anti_dumping": {"CN": "19.7% (definitive measure)", "IN": "None"},
        "preferential_rates": {"CN": "MFN + AD", "KR": "0% under UK-Korea FTA"},
        "notes": "Cold-rolled flat products — higher AD duty than hot-rolled"
    },
    {
        "hs_code": "7213",
        "description": "steel wire rod",
        "uk_mfn_rate": "0%",
        "anti_dumping": {"CN": "None currently", "TR": "None"},
        "preferential_rates": {},
        "notes": "Standard MFN rate applies for most origins"
    },
    {
        "hs_code": "5208",
        "description": "woven cotton fabrics textiles",
        "uk_mfn_rate": "8%",
        "anti_dumping": {"CN": "None"},
        "preferential_rates": {"BD": "0% under UK GSP", "PK": "0% under UK GSP"},
        "notes": "Developing country preferential access under UK GSP scheme"
    },
    {
        "hs_code": "8471",
        "description": "computers laptops electronics automatic data processing",
        "uk_mfn_rate": "0%",
        "anti_dumping": {"CN": "None"},
        "preferential_rates": {},
        "notes": "IT Agreement — zero duty for most electronic products"
    },
    {
        "hs_code": "2709",
        "description": "crude petroleum oil",
        "uk_mfn_rate": "0%",
        "anti_dumping": {"SA": "None", "AE": "None", "RU": "Sanctioned — import prohibited"},
        "preferential_rates": {},
        "notes": "Russian crude oil imports prohibited under UK sanctions"
    },
    {
        "hs_code": "8703",
        "description": "passenger vehicles cars automotive",
        "uk_mfn_rate": "6.5%",
        "anti_dumping": {"CN": "Under review 2026"},
        "preferential_rates": {"JP": "0% under UK-Japan CEPA", "KR": "0% under UK-Korea FTA"},
        "notes": "Electric vehicles from China under trade remedy investigation"
    },
]

# Write files
(DATA_DIR / "ports.json").write_text(json.dumps(ports, indent=2))
(DATA_DIR / "suppliers.json").write_text(json.dumps(suppliers, indent=2))
(DATA_DIR / "tariffs.json").write_text(json.dumps(tariffs, indent=2))

print("Data files created successfully")
print(f"  ports.json: {len(ports)} records")
print(f"  suppliers.json: {len(suppliers)} records")
print(f"  tariffs.json: {len(tariffs)} records")
