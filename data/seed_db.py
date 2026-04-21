"""
Seed the SQLite knowledge base with:
- Global port directory (50 major ports)
- Supplier directory
- HS tariff codes for common traded commodities
- Freight rate table
"""
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "lec_trade.db")


def seed():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # ── Ports ─────────────────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS ports (
            code TEXT PRIMARY KEY,
            name TEXT,
            country TEXT,
            region TEXT,
            lat REAL,
            lon REAL,
            annual_teu_millions REAL
        )
    """)

    ports = [
        ("CNSHA", "Shanghai", "China", "Asia-Pacific", 31.23, 121.47, 47.3),
        ("CNNGB", "Ningbo-Zhoushan", "China", "Asia-Pacific", 29.87, 121.55, 33.4),
        ("CNSZX", "Shenzhen", "China", "Asia-Pacific", 22.54, 114.06, 29.1),
        ("CNGZU", "Guangzhou", "China", "Asia-Pacific", 23.10, 113.26, 24.2),
        ("SGSIN", "Singapore", "Singapore", "Asia-Pacific", 1.26, 103.82, 37.3),
        ("KRPUS", "Busan", "South Korea", "Asia-Pacific", 35.10, 129.04, 21.7),
        ("JPOSA", "Osaka", "Japan", "Asia-Pacific", 34.65, 135.43, 2.3),
        ("JPTYO", "Tokyo", "Japan", "Asia-Pacific", 35.62, 139.78, 4.5),
        ("HKHKG", "Hong Kong", "Hong Kong", "Asia-Pacific", 22.29, 114.16, 18.0),
        ("TWKHH", "Kaohsiung", "Taiwan", "Asia-Pacific", 22.62, 120.27, 10.4),
        ("MYPKG", "Port Klang", "Malaysia", "Asia-Pacific", 3.00, 101.40, 13.7),
        ("IDTPP", "Tanjung Priok", "Indonesia", "Asia-Pacific", -6.10, 106.88, 8.1),
        ("INBOM", "Mumbai (JNPT)", "India", "South Asia", 18.95, 72.95, 6.0),
        ("INNSA", "Nhava Sheva", "India", "South Asia", 18.95, 72.95, 5.8),
        ("GBFXT", "Felixstowe", "United Kingdom", "Europe", 51.96, 1.35, 4.1),
        ("GBLGP", "London Gateway", "United Kingdom", "Europe", 51.51, 0.47, 1.8),
        ("GBSOU", "Southampton", "United Kingdom", "Europe", 50.90, -1.40, 1.9),
        ("NLRTM", "Rotterdam", "Netherlands", "Europe", 51.92, 4.48, 14.8),
        ("DEHAM", "Hamburg", "Germany", "Europe", 53.55, 9.99, 8.9),
        ("BEANR", "Antwerp", "Belgium", "Europe", 51.26, 4.40, 12.0),
        ("FRMRS", "Marseille", "France", "Europe", 43.30, 5.37, 1.5),
        ("ESVLC", "Valencia", "Spain", "Europe", 39.47, -0.33, 5.4),
        ("ITGOA", "Genoa", "Italy", "Europe", 44.41, 8.93, 2.6),
        ("USLAX", "Los Angeles", "USA", "North America", 33.74, -118.26, 10.7),
        ("USNYC", "New York/New Jersey", "USA", "North America", 40.69, -74.16, 9.5),
        ("USHOU", "Houston", "USA", "North America", 29.73, -95.27, 3.0),
        ("CAVAN", "Vancouver", "Canada", "North America", 49.29, -123.11, 3.5),
        ("BRSSZ", "Santos", "Brazil", "South America", -23.95, -46.33, 4.3),
        ("AEDXB", "Dubai (Jebel Ali)", "UAE", "Middle East", 25.01, 55.06, 14.0),
        ("ZADUR", "Durban", "South Africa", "Africa", -29.87, 31.03, 2.9),
        ("EGPSD", "Port Said", "Egypt", "Africa/Middle East", 31.26, 32.31, 4.5),
        ("MAPTM", "Tanger Med", "Morocco", "Africa", 35.88, -5.50, 7.4),
        ("AUMEL", "Melbourne", "Australia", "Oceania", -37.81, 144.97, 3.2),
        ("AUSYD", "Sydney", "Australia", "Oceania", -33.87, 151.21, 2.5),
        ("RUPVK", "Vladivostok", "Russia", "Asia-Pacific", 43.12, 131.89, 0.8),
        ("TRIST", "Istanbul", "Turkey", "Europe/Asia", 41.02, 28.97, 1.5),
        ("GRPIR", "Piraeus", "Greece", "Europe", 37.94, 23.63, 5.6),
        ("PAKHI", "Karachi", "Pakistan", "South Asia", 24.86, 66.99, 2.5),
        ("LKCMB", "Colombo", "Sri Lanka", "South Asia", 6.93, 79.85, 7.3),
        ("VNSGN", "Ho Chi Minh City", "Vietnam", "Asia-Pacific", 10.75, 106.68, 7.0),
    ]
    c.executemany("INSERT OR REPLACE INTO ports VALUES (?,?,?,?,?,?,?)", ports)

    # ── Suppliers ─────────────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            country TEXT,
            commodity TEXT,
            port_code TEXT,
            min_order_tonnes REAL,
            price_usd_per_tonne REAL,
            lead_time_days INTEGER,
            reliability_score REAL
        )
    """)

    suppliers = [
        ("Baosteel Group", "China", "Steel", "CNSHA", 100, 650, 30, 0.95),
        ("China Copper Corp", "China", "Copper", "CNSHA", 50, 8500, 25, 0.92),
        ("Sinopec Chemicals", "China", "Chemicals", "CNNGB", 200, 420, 35, 0.88),
        ("Jiangsu Textile Co", "China", "Textiles", "CNSHA", 10, 3200, 20, 0.90),
        ("SAIL India", "India", "Steel", "INNSA", 100, 620, 40, 0.85),
        ("Hindalco Industries", "India", "Aluminium", "INBOM", 50, 2100, 35, 0.87),
        ("Tata Chemicals", "India", "Chemicals", "INBOM", 100, 380, 30, 0.91),
        ("PT Aneka Tambang", "Indonesia", "Nickel", "IDTPP", 50, 14000, 45, 0.83),
        ("Korean Steel Co", "South Korea", "Steel", "KRPUS", 100, 680, 28, 0.94),
        ("Vietnam Textiles", "Vietnam", "Textiles", "VNSGN", 5, 2800, 18, 0.86),
        ("Dubai Aluminium", "UAE", "Aluminium", "AEDXB", 50, 2050, 20, 0.93),
        ("BHP Billiton", "Australia", "Iron Ore", "AUMEL", 500, 120, 25, 0.97),
        ("Rio Tinto", "Australia", "Copper", "AUMEL", 100, 8200, 30, 0.96),
        ("Anglo American", "South Africa", "Platinum", "ZADUR", 1, 29000, 20, 0.95),
        ("CVRD Brazil", "Brazil", "Iron Ore", "BRSSZ", 500, 110, 35, 0.93),
    ]
    c.executemany(
        "INSERT OR REPLACE INTO suppliers "
        "(name, country, commodity, port_code, min_order_tonnes, "
        "price_usd_per_tonne, lead_time_days, reliability_score) "
        "VALUES (?,?,?,?,?,?,?,?)",
        suppliers
    )

    # ── HS Tariff Codes ────────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS hs_tariffs (
            hs_code TEXT PRIMARY KEY,
            description TEXT,
            commodity TEXT,
            uk_tariff_pct REAL,
            eu_tariff_pct REAL,
            us_tariff_pct REAL,
            notes TEXT
        )
    """)

    tariffs = [
        ("7208", "Flat-rolled steel products", "Steel", 0.0, 0.0, 25.0,
         "UK steel tariff suspended post-Brexit for most origins"),
        ("7403", "Refined copper", "Copper", 0.0, 0.0, 0.0,
         "Zero tariff under most UK trade agreements"),
        ("7601", "Unwrought aluminium", "Aluminium", 0.0, 0.0, 10.0,
         "UK Global Tariff: 0% for most origins"),
        ("7502", "Unwrought nickel", "Nickel", 0.0, 0.0, 0.0,
         "Strategic material, zero tariff"),
        ("2601", "Iron ores and concentrates", "Iron Ore", 0.0, 0.0, 0.0,
         "Raw material, globally zero tariffed"),
        ("7110", "Platinum group metals", "Platinum", 0.0, 0.0, 0.0,
         "Precious metals, zero tariff"),
        ("6101", "Overcoats and similar articles (knitted)", "Textiles", 12.0, 12.0, 32.0,
         "Textiles attract significant tariffs"),
        ("6203", "Men suits, jackets, trousers", "Textiles", 12.0, 12.0, 16.6,
         "Standard clothing tariff"),
        ("2902", "Cyclic hydrocarbons (chemicals)", "Chemicals", 3.5, 5.5, 3.7,
         "Chemical intermediates"),
        ("2915", "Saturated acyclic mono carboxylic acids", "Chemicals", 4.0, 6.5, 4.2,
         "Industrial chemicals"),
        ("8471", "Computers and data processing machines", "Electronics", 0.0, 0.0, 0.0,
         "ITA agreement: zero tariff globally"),
        ("8517", "Telephone sets including smartphones", "Electronics", 0.0, 0.0, 0.0,
         "ITA agreement"),
        ("8703", "Motor cars and vehicles", "Automotive", 6.5, 10.0, 2.5,
         "UK-EU TCA: 0% with rules of origin"),
        ("0901", "Coffee", "Agricultural", 0.0, 0.0, 0.0,
         "Unroasted coffee: zero tariff"),
        ("1001", "Wheat", "Agricultural", 0.0, 0.0, 0.0,
         "UK Global Tariff: 0% in-quota"),
    ]
    c.executemany("INSERT OR REPLACE INTO hs_tariffs VALUES (?,?,?,?,?,?,?)", tariffs)

    # ── Freight Rates ──────────────────────────────────────────────────────
    c.execute("""
        CREATE TABLE IF NOT EXISTS freight_rates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            origin_port TEXT,
            dest_port TEXT,
            commodity_type TEXT,
            rate_usd_per_tonne REAL,
            transit_days INTEGER,
            notes TEXT
        )
    """)

    freight = [
        ("CNSHA", "GBFXT", "General Cargo", 85, 28, "Shanghai to Felixstowe FCL"),
        ("CNSHA", "GBLGP", "General Cargo", 90, 30, "Shanghai to London Gateway"),
        ("CNSHA", "NLRTM", "General Cargo", 75, 26, "Shanghai to Rotterdam"),
        ("CNNGB", "GBFXT", "General Cargo", 82, 28, "Ningbo to Felixstowe"),
        ("INBOM", "GBFXT", "General Cargo", 65, 22, "Mumbai to Felixstowe"),
        ("INNSA", "GBLGP", "General Cargo", 68, 24, "Nhava Sheva to London Gateway"),
        ("AEDXB", "GBFXT", "General Cargo", 45, 18, "Dubai to Felixstowe"),
        ("AUMEL", "GBFXT", "Bulk Dry", 35, 35, "Melbourne to Felixstowe bulk"),
        ("BRSSZ", "GBLGP", "Bulk Dry", 30, 20, "Santos to London Gateway bulk"),
        ("CNSHA", "USLAX", "General Cargo", 95, 14, "Shanghai to Los Angeles"),
        ("CNSHA", "SGSIN", "General Cargo", 25, 5, "Shanghai to Singapore feeder"),
        ("SGSIN", "GBFXT", "General Cargo", 72, 22, "Singapore to Felixstowe"),
        ("KRPUS", "GBFXT", "General Cargo", 88, 26, "Busan to Felixstowe"),
        ("ZADUR", "GBFXT", "Bulk Dry", 42, 16, "Durban to Felixstowe"),
        ("VNSGN", "GBFXT", "General Cargo", 78, 25, "Ho Chi Minh to Felixstowe"),
    ]
    c.executemany(
        "INSERT OR REPLACE INTO freight_rates "
        "(origin_port, dest_port, commodity_type, rate_usd_per_tonne, transit_days, notes) "
        "VALUES (?,?,?,?,?,?)",
        freight
    )

    conn.commit()
    conn.close()
    print(f"Database seeded at {DB_PATH}")
    print(f"  - {len(ports)} ports")
    print(f"  - {len(suppliers)} suppliers")
    print(f"  - {len(tariffs)} HS tariff codes")
    print(f"  - {len(freight)} freight routes")


if __name__ == "__main__":
    seed()
