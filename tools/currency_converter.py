"""Tool 5: Currency Converter — live rates via Frankfurter API (no key needed)."""
import httpx
from langchain_core.tools import tool
from datetime import datetime

# Fallback rates if API is unavailable
FALLBACK_RATES = {
    "USD": 1.0,
    "GBP": 0.789,
    "EUR": 0.921,
    "CNY": 7.243,
    "JPY": 149.50,
    "HKD": 7.821,
    "SGD": 1.342,
    "AED": 3.673,
    "INR": 83.12,
    "AUD": 1.537,
}

_rate_cache = {}
_cache_time = None


def _get_rates(base: str = "USD") -> dict:
    """Fetch live rates from Frankfurter API with caching."""
    global _rate_cache, _cache_time
    
    now = datetime.now()
    if _cache_time and (now - _cache_time).seconds < 3600 and base in _rate_cache:
        return _rate_cache[base]
    
    try:
        response = httpx.get(
            f"https://api.frankfurter.app/latest?from={base}",
            timeout=5.0
        )
        if response.status_code == 200:
            data = response.json()
            rates = data.get("rates", {})
            rates[base] = 1.0
            _rate_cache[base] = rates
            _cache_time = now
            return rates
    except Exception:
        pass
    
    # Use fallback rates
    if base == "USD":
        return FALLBACK_RATES
    # Convert fallback to requested base
    if base in FALLBACK_RATES:
        base_rate = FALLBACK_RATES[base]
        return {k: v / base_rate for k, v in FALLBACK_RATES.items()}
    return FALLBACK_RATES


@tool
def currency_converter_tool(amount: float, from_currency: str, to_currency: str) -> str:
    """
    Convert amounts between currencies using live exchange rates.
    Essential for cross-border trade calculations involving GBP, USD, CNY, EUR, etc.
    
    Use for:
    - Converting invoice amounts between currencies
    - Calculating total costs in home currency
    - Comparing prices across markets
    
    Args:
        amount: The numeric amount to convert (e.g., 2750000.0)
        from_currency: Source currency code (e.g., "USD", "CNY", "GBP", "EUR")
        to_currency: Target currency code (e.g., "GBP", "USD", "CNY")
    
    Returns the converted amount with the exchange rate used.
    """
    from_currency = from_currency.upper().strip()
    to_currency = to_currency.upper().strip()
    
    try:
        rates = _get_rates(from_currency)
        
        if to_currency not in rates:
            available = ", ".join(sorted(rates.keys()))
            return f"Currency '{to_currency}' not available. Supported: {available}"
        
        rate = rates[to_currency]
        converted = amount * rate
        
        source = "live Frankfurter API" if _cache_time else "fallback rates"
        
        return (
            f"Currency Conversion ({source}):\n"
            f"  {amount:,.2f} {from_currency} = {converted:,.2f} {to_currency}\n"
            f"  Exchange rate: 1 {from_currency} = {rate:.6f} {to_currency}\n"
            f"  Inverse rate: 1 {to_currency} = {1/rate:.6f} {from_currency}"
        )
    except Exception as e:
        return f"Currency conversion error: {str(e)}"
