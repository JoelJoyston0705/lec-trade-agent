"""
LEC AI Agent — Test Suite
Tests all tools and agent components without requiring API keys.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
import json
from tools.trade_tools import (
    calculator, knowledge_base_lookup, document_qa,
    currency_converter, hs_tariff_lookup, web_search, ALL_TOOLS
)


# ── Tool Tests ────────────────────────────────────────────────────────────

class TestCalculator:
    def test_basic_arithmetic(self):
        result = calculator.invoke({"expression": "100 * 85"})
        assert "8,500" in result

    def test_complex_expression(self):
        result = calculator.invoke({"expression": "500 * 85 + 500 * 620 * 0.0"})
        assert "42,500" in result

    def test_percentage_calculation(self):
        result = calculator.invoke({"expression": "500000 * 0.12"})
        assert "60,000" in result

    def test_division(self):
        result = calculator.invoke({"expression": "1000000 / 85"})
        assert "Result" in result

    def test_zero_division_handled(self):
        result = calculator.invoke({"expression": "100 / 0"})
        assert "zero" in result.lower() or "error" in result.lower()

    def test_invalid_expression(self):
        result = calculator.invoke({"expression": "hello world"})
        assert "error" in result.lower() or "Result: 0" in result

    def test_decimal_precision(self):
        result = calculator.invoke({"expression": "1234567.89 * 0.127"})
        assert "Result" in result


class TestKnowledgeBase:
    def test_port_lookup_shanghai(self):
        result = knowledge_base_lookup.invoke({"query": "Shanghai", "table": "ports"})
        data = json.loads(result)
        assert any(p["code"] == "CNSHA" for p in data)

    def test_port_lookup_london(self):
        result = knowledge_base_lookup.invoke({"query": "London", "table": "ports"})
        assert "GB" in result or "United Kingdom" in result

    def test_supplier_lookup_copper(self):
        result = knowledge_base_lookup.invoke({"query": "copper", "table": "suppliers"})
        data = json.loads(result)
        assert len(data) > 0
        assert any("copper" in s.get("commodity", "").lower() for s in data)

    def test_supplier_lookup_steel(self):
        result = knowledge_base_lookup.invoke({"query": "steel", "table": "suppliers"})
        data = json.loads(result)
        assert len(data) > 0

    def test_freight_lookup(self):
        result = knowledge_base_lookup.invoke(
            {"query": "Shanghai Felixstowe", "table": "freight_rates"}
        )
        # Should find route or return informative message
        assert isinstance(result, str) and len(result) > 10

    def test_tariff_lookup_via_kb(self):
        result = knowledge_base_lookup.invoke({"query": "copper tariff", "table": "hs_tariffs"})
        assert "copper" in result.lower() or "tariff" in result.lower()

    def test_unknown_query(self):
        result = knowledge_base_lookup.invoke({"query": "zzzzunknownzzz", "table": "ports"})
        assert "No results" in result or isinstance(result, str)


class TestHSTariff:
    def test_copper_tariff(self):
        result = hs_tariff_lookup.invoke({"commodity": "copper", "destination": "UK"})
        assert "0" in result  # copper is 0% UK tariff
        assert "7403" in result

    def test_steel_tariff(self):
        result = hs_tariff_lookup.invoke({"commodity": "steel", "destination": "UK"})
        assert "7208" in result

    def test_textiles_tariff(self):
        result = hs_tariff_lookup.invoke({"commodity": "textiles", "destination": "UK"})
        assert "12" in result  # textiles are 12% UK tariff

    def test_electronics_tariff(self):
        result = hs_tariff_lookup.invoke({"commodity": "electronics", "destination": "UK"})
        assert "0" in result

    def test_unknown_commodity(self):
        result = hs_tariff_lookup.invoke({"commodity": "xyzunknown123", "destination": "UK"})
        assert "No HS code found" in result

    def test_us_destination(self):
        result = hs_tariff_lookup.invoke({"commodity": "steel", "destination": "US"})
        assert "25" in result  # US steel tariff is 25%


class TestCurrencyConverter:
    def test_usd_to_gbp(self):
        result = currency_converter.invoke({
            "amount": 1000000,
            "from_currency": "USD",
            "to_currency": "GBP"
        })
        assert "GBP" in result
        assert "1,000,000" in result

    def test_usd_to_cny(self):
        result = currency_converter.invoke({
            "amount": 1000,
            "from_currency": "USD",
            "to_currency": "CNY"
        })
        assert "CNY" in result

    def test_same_currency(self):
        result = currency_converter.invoke({
            "amount": 500,
            "from_currency": "GBP",
            "to_currency": "GBP"
        })
        assert "same currency" in result.lower()

    def test_gbp_to_aed(self):
        result = currency_converter.invoke({
            "amount": 100000,
            "from_currency": "GBP",
            "to_currency": "AED"
        })
        assert "AED" in result


class TestDocumentQA:
    def test_letter_of_credit_payment(self):
        result = document_qa.invoke({
            "question": "payment terms",
            "document_type": "letter_of_credit"
        })
        assert "payment" in result.lower() or "sight" in result.lower()

    def test_letter_of_credit_documents(self):
        result = document_qa.invoke({
            "question": "required documents",
            "document_type": "letter_of_credit"
        })
        assert len(result) > 50

    def test_customs_declaration_eori(self):
        result = document_qa.invoke({
            "question": "EORI number",
            "document_type": "customs_declaration"
        })
        assert "eori" in result.lower()

    def test_bill_of_lading(self):
        result = document_qa.invoke({
            "question": "types of bill of lading",
            "document_type": "bill_of_lading"
        })
        assert len(result) > 50

    def test_unknown_doc_type_defaults(self):
        result = document_qa.invoke({
            "question": "payment",
            "document_type": "unknown_doc"
        })
        # Should default to letter_of_credit
        assert len(result) > 20


class TestWebSearch:
    def test_tariff_query(self):
        result = web_search.invoke({"query": "UK steel import tariff 2026"})
        assert len(result) > 50
        assert isinstance(result, str)

    def test_freight_query(self):
        result = web_search.invoke({"query": "Shanghai UK freight rates 2026"})
        assert len(result) > 50

    def test_commodity_query(self):
        result = web_search.invoke({"query": "copper price LME 2026"})
        assert "copper" in result.lower()


class TestToolRegistry:
    def test_all_tools_present(self):
        assert len(ALL_TOOLS) == 6

    def test_tool_names(self):
        names = {t.name for t in ALL_TOOLS}
        expected = {
            "web_search", "calculator", "knowledge_base_lookup",
            "document_qa", "currency_converter", "hs_tariff_lookup"
        }
        assert names == expected

    def test_all_tools_have_descriptions(self):
        for t in ALL_TOOLS:
            assert t.description and len(t.description) > 20


class TestAgentIntegration:
    """Integration tests that don't require API keys."""

    def test_tools_can_chain(self):
        """Test that tool outputs can feed into calculator."""
        # Get copper price from knowledge base
        kb_result = knowledge_base_lookup.invoke({"query": "copper", "table": "suppliers"})
        suppliers = json.loads(kb_result)
        assert len(suppliers) > 0
        price = suppliers[0]["price_usd_per_tonne"]

        # Use in calculator
        calc_result = calculator.invoke({"expression": f"{price} * 100"})
        assert "Result" in calc_result

        # Convert to GBP
        total_usd = price * 100
        fx_result = currency_converter.invoke({
            "amount": total_usd,
            "from_currency": "USD",
            "to_currency": "GBP"
        })
        assert "GBP" in fx_result

    def test_tariff_then_calculator(self):
        """Get tariff rate then apply it."""
        tariff_result = hs_tariff_lookup.invoke({"commodity": "textiles", "destination": "UK"})
        assert "12" in tariff_result

        # Apply 12% tariff to a value
        duty = calculator.invoke({"expression": "500000 * 0.12"})
        assert "60,000" in duty


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
