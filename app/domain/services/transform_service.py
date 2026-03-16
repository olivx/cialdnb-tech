from decimal import Decimal
from typing import Any

RATES = {
    "BRL": Decimal("1.0"),
    "USD": Decimal("5.0"),
    "EUR": Decimal("5.4"),
}


class TransformService:
    """Service for transforming and enriching transaction data"""

    def __init__(self, currency_rates: dict[str, Decimal] = None):
        self.currency_rates = currency_rates or RATES

    def convert_to_base_currency(self, amount: float, currency: str) -> float:
        if currency not in self.currency_rates:
            raise ValueError(f"Unsupported currency: {currency}. Supported: {list(self.currency_rates.keys())}")

        rate = self.currency_rates[currency]
        return float(Decimal(str(amount)) * rate)

    def convert_transaction_amount(self, transaction: dict[str, Any]) -> dict[str, Any]:
        amount_base = self.convert_to_base_currency(transaction["amount"], transaction["currency"])
        return {**transaction, "amount_base": amount_base}
