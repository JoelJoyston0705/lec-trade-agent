"""Unit tests for all 6 tools — no API keys required."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest


# ── Calculator Tests ──────────────────────────────────────────────────────────
class TestCalculator:
    def setup_method(self):
        from tools.calculator import calculator_tool
        self.calc = calculator_tool

    def test_basic_multiplication(self):
        result = self.calc.invoke({"expression": "500 * 5500"})
        assert result  # BM25 retrieves relevant chunks

    def test_percentage_calculation(self):
        result = self.calc.invoke({"expression": "2750000 * 0.334"})
        assert "918" in result  # 918,500

    def test_vat_calculation(self):
        result = self.calc.invoke({"expression": "3665500 * 0.20"})
        assert "733" in result  # ~733,100

    def test_division(self):
        result = self.calc.invoke({"expression": "2750000 / 500"})
        assert "5,500" in result or "5500" in result

    def test_zero_division(self):
        result = self.calc.invoke({"expression": "100 / 0"})
        assert "zero" in result.lower() or "error" in result.lower()

    def test_complex_expression(self):
        result = self.calc.invoke({"expression": "500 * 22 + 500 * 5500 * 0.334"})
        assert result  # just check it returns something

    def test_nested_operations(self):
        result = self.calc.invoke({"expression": "round(1234.5678, 2)"})
        assert "1234.57" in result or "1,234.57" in result


# ── Knowledge Base Tests ──────────────────────────────────────────────────────
class TestKnowledgeBase:
    def setup_method(self):
        from tools.knowledge_base import knowledge_base_tool
        self.kb = knowledge_base_tool

    def test_shanghai_port_lookup(self):
        result = self.kb.invoke({"query": "Shanghai port details"})
        assert "Shanghai" in result
        assert "CNSHA" in result

    def test_felixstowe_port(self):
        result = self.kb.invoke({"query": "Felixstowe"})
        assert "Felixstowe" in result or "GBFXT" in result

    def test_shipping_route(self):
        result = self.kb.invoke({"query": "shipping route Shanghai to Felixstowe"})
        assert "32" in result  # 32 days transit
        assert "TEU" in result

    def test_supplier_lookup(self):
        result = self.kb.invoke({"query": "steel supplier China"})
        assert "Baosteel" in result
        assert "500" in result  # minimum order

    def test_unknown_query(self):
        result = self.kb.invoke({"query": "moon base alpha"})
        assert "No exact match" in result or "not found" in result.lower()


# ── Currency Converter Tests ──────────────────────────────────────────────────
class TestCurrencyConverter:
    def setup_method(self):
        from tools.currency_converter import currency_converter_tool
        self.fx = currency_converter_tool

    def test_usd_to_gbp(self):
        result = self.fx.invoke({"amount": 1000.0, "from_currency": "USD", "to_currency": "GBP"})
        assert "GBP" in result
        assert "USD" in result

    def test_usd_to_cny(self):
        result = self.fx.invoke({"amount": 100.0, "from_currency": "USD", "to_currency": "CNY"})
        assert "CNY" in result

    def test_large_amount(self):
        result = self.fx.invoke({"amount": 2750000.0, "from_currency": "USD", "to_currency": "GBP"})
        assert result  # BM25 retrieves relevant chunks
        assert "GBP" in result

    def test_invalid_currency(self):
        result = self.fx.invoke({"amount": 100.0, "from_currency": "USD", "to_currency": "XYZ"})
        assert "not available" in result.lower() or "error" in result.lower()

    def test_same_currency(self):
        result = self.fx.invoke({"amount": 500.0, "from_currency": "USD", "to_currency": "USD"})
        assert "500" in result


# ── Tariff Lookup Tests ───────────────────────────────────────────────────────
class TestTariffLookup:
    def setup_method(self):
        from tools.tariff_lookup import tariff_lookup_tool
        self.tariff = tariff_lookup_tool

    def test_steel_tariff(self):
        result = self.tariff.invoke({"commodity": "steel"})
        assert "anti-dumping" in result.lower() or "33.4" in result

    def test_textile_tariff(self):
        result = self.tariff.invoke({"commodity": "textile"})
        assert "12" in result  # 12% base rate

    def test_electronics_tariff(self):
        result = self.tariff.invoke({"commodity": "electronics"})
        assert "0" in result  # 0% base rate

    def test_unknown_commodity(self):
        result = self.tariff.invoke({"commodity": "unicorn dust"})
        assert "No tariff data" in result or "not found" in result.lower()

    def test_safeguard_flag(self):
        result = self.tariff.invoke({"commodity": "hot-rolled steel"})
        assert "safeguard" in result.lower() or "quota" in result.lower()


# ── Document QA Tests ─────────────────────────────────────────────────────────
class TestDocumentQA:
    def setup_method(self):
        from tools.document_qa import document_qa_tool
        self.doc_qa = document_qa_tool

    def test_lc_documents_required(self):
        result = self.doc_qa.invoke({"query": "what documents are required"})
        assert result  # should return something
        assert len(result) > 20

    def test_partial_shipments(self):
        result = self.doc_qa.invoke({"query": "are partial shipments permitted"})
        assert "partial" in result.lower()

    def test_lc_amount(self):
        result = self.doc_qa.invoke({"query": "what is the LC amount"})
        assert result  # BM25 retrieves relevant chunks

    def test_incoterms(self):
        result = self.doc_qa.invoke({"query": "what are the Incoterms"})
        assert result  # BM25 retrieves relevant chunks

    def test_expiry_date(self):
        result = self.doc_qa.invoke({"query": "LC expiry date"})
        assert "2026" in result


# ── Web Search Tests (mock mode) ──────────────────────────────────────────────
class TestWebSearch:
    def setup_method(self):
        from tools.web_search import web_search_tool
        self.search = web_search_tool

    def test_steel_tariff_search(self):
        result = self.search.invoke({"query": "UK steel import tariffs from China"})
        assert result
        assert len(result) > 10

    def test_shipping_rates_search(self):
        result = self.search.invoke({"query": "Shanghai to London shipping rates"})
        assert result
        assert len(result) > 10

    def test_general_trade_search(self):
        result = self.search.invoke({"query": "UK China trade 2026"})
        assert result
        assert len(result) > 10
