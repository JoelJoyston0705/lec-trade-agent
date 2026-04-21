from .web_search import web_search_tool
from .calculator import calculator_tool
from .knowledge_base import knowledge_base_tool
from .document_qa import document_qa_tool
from .currency_converter import currency_converter_tool
from .tariff_lookup import tariff_lookup_tool

ALL_TOOLS = [
    web_search_tool,
    calculator_tool,
    knowledge_base_tool,
    document_qa_tool,
    currency_converter_tool,
    tariff_lookup_tool,
]
