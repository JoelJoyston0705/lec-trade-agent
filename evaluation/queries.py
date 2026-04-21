"""
Evaluation dataset: 10 multi-step trade queries with graded success criteria.
Each query tests multiple tools and reasoning steps.
"""

EVALUATION_QUERIES = [
    {
        "id": "Q01",
        "query": "What is the total cost in GBP to import 500 tonnes of hot-rolled steel from Shanghai to Felixstowe, including shipping, anti-dumping duty, and import VAT? The steel costs USD 5,500 per tonne CIF.",
        "required_tools": ["knowledge_base_tool", "tariff_lookup_tool", "calculator_tool", "currency_converter_tool"],
        "success_criteria": {
            "must_contain": ["GBP", "anti-dumping", "VAT", "tonne"],
            "must_use_tools": ["calculator_tool", "currency_converter_tool", "tariff_lookup_tool"],
            "numeric_answer": True,
        },
        "expected_concepts": ["CIF value", "anti-dumping 33.4%", "VAT 20%", "currency conversion"],
        "difficulty": "hard",
    },
    {
        "id": "Q02",
        "query": "What documents are required to complete the Letter of Credit LC-2026-LEC-0047, and are partial shipments permitted?",
        "required_tools": ["document_qa_tool"],
        "success_criteria": {
            "must_contain": ["bill of lading", "invoice", "partial"],
            "must_use_tools": ["document_qa_tool"],
            "numeric_answer": False,
        },
        "expected_concepts": ["6 documents required", "partial shipments NOT permitted"],
        "difficulty": "easy",
    },
    {
        "id": "Q03",
        "query": "How long does it take to ship goods from Shanghai to Felixstowe, and what is the container rate per TEU? Convert the rate to GBP.",
        "required_tools": ["knowledge_base_tool", "currency_converter_tool"],
        "success_criteria": {
            "must_contain": ["days", "TEU", "GBP"],
            "must_use_tools": ["knowledge_base_tool", "currency_converter_tool"],
            "numeric_answer": True,
        },
        "expected_concepts": ["32 days", "$3,000/TEU", "GBP conversion"],
        "difficulty": "medium",
    },
    {
        "id": "Q04",
        "query": "What is the minimum order quantity from Baosteel, their lead time, and what is the total cost for a minimum order at USD 5,200 per tonne? Show the answer in both USD and GBP.",
        "required_tools": ["knowledge_base_tool", "calculator_tool", "currency_converter_tool"],
        "success_criteria": {
            "must_contain": ["500", "tonne", "USD", "GBP", "lead time"],
            "must_use_tools": ["knowledge_base_tool", "calculator_tool", "currency_converter_tool"],
            "numeric_answer": True,
        },
        "expected_concepts": ["500 tonnes minimum", "45 days lead time", "USD 2,600,000", "GBP conversion"],
        "difficulty": "medium",
    },
    {
        "id": "Q05",
        "query": "What are the UK import tariff rates for textiles imported from China? What is the duty on a £500,000 garment order?",
        "required_tools": ["tariff_lookup_tool", "calculator_tool"],
        "success_criteria": {
            "must_contain": ["12%", "GBP", "duty"],
            "must_use_tools": ["tariff_lookup_tool", "calculator_tool"],
            "numeric_answer": True,
        },
        "expected_concepts": ["12% base rate", "£60,000 duty", "HS code 6109/6203"],
        "difficulty": "medium",
    },
    {
        "id": "Q06",
        "query": "Compare shipping from Shanghai to Felixstowe versus Shanghai to Rotterdam. Which is faster and cheaper per TEU? Show the cost difference in USD.",
        "required_tools": ["knowledge_base_tool", "calculator_tool"],
        "success_criteria": {
            "must_contain": ["Felixstowe", "Rotterdam", "TEU", "days"],
            "must_use_tools": ["knowledge_base_tool", "calculator_tool"],
            "numeric_answer": True,
        },
        "expected_concepts": ["Rotterdam 28 days vs Felixstowe 32 days", "$200 cheaper to Rotterdam"],
        "difficulty": "medium",
    },
    {
        "id": "Q07",
        "query": "What is the Incoterms basis for the LEC steel Letter of Credit, and what does CIF mean for the buyer's obligations?",
        "required_tools": ["document_qa_tool"],
        "success_criteria": {
            "must_contain": ["CIF", "Incoterms", "insurance"],
            "must_use_tools": ["document_qa_tool"],
            "numeric_answer": False,
        },
        "expected_concepts": ["CIF 2020", "seller pays freight and insurance", "risk transfers at port of loading"],
        "difficulty": "easy",
    },
    {
        "id": "Q08",
        "query": "If LEC receives USD 3,500,000 from a Chinese buyer today, how much is that in GBP and EUR? Also, what would it be in Singapore dollars for a transshipment payment?",
        "required_tools": ["currency_converter_tool"],
        "success_criteria": {
            "must_contain": ["GBP", "EUR", "SGD"],
            "must_use_tools": ["currency_converter_tool"],
            "numeric_answer": True,
        },
        "expected_concepts": ["USD to GBP", "USD to EUR", "USD to SGD", "three conversions"],
        "difficulty": "medium",
    },
    {
        "id": "Q09",
        "query": "What are current UK steel import restrictions from China, and does the LEC steel order face any quota or safeguard measures?",
        "required_tools": ["web_search_tool", "tariff_lookup_tool"],
        "success_criteria": {
            "must_contain": ["safeguard", "quota", "anti-dumping"],
            "must_use_tools": ["tariff_lookup_tool"],
            "numeric_answer": False,
        },
        "expected_concepts": ["steel safeguard measures", "TRQ", "33.4% anti-dumping"],
        "difficulty": "hard",
    },
    {
        "id": "Q10",
        "query": "Plan a complete shipment: 500 tonnes of steel from Baosteel Shanghai to LEC London. Calculate total days from order to delivery (lead time + transit), total landed cost in GBP including all duties and VAT at USD 5,500/tonne CIF, and identify the required documents.",
        "required_tools": ["knowledge_base_tool", "tariff_lookup_tool", "calculator_tool", "currency_converter_tool", "document_qa_tool"],
        "success_criteria": {
            "must_contain": ["days", "GBP", "document", "VAT"],
            "must_use_tools": ["knowledge_base_tool", "tariff_lookup_tool", "calculator_tool", "currency_converter_tool"],
            "numeric_answer": True,
        },
        "expected_concepts": ["77 days total (45 lead + 32 transit)", "full landed cost calculation", "LC documents"],
        "difficulty": "hard",
    },
]
