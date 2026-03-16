from decimal import Decimal

import pytest

from app.domain.services.transform_service import TransformService


class TestTransformService:

    def test_convert_brl_to_base(self):
        service = TransformService()
        result = service.convert_to_base_currency(100.0, "BRL")

        assert result == 100.0

    def test_convert_usd_to_base(self):
        service = TransformService()
        result = service.convert_to_base_currency(100.0, "USD")

        assert result == 500.0

    def test_convert_eur_to_base(self):
        service = TransformService()
        result = service.convert_to_base_currency(100.0, "EUR")

        assert result == 540.0

    def test_convert_unsupported_currency(self):
        service = TransformService()

        with pytest.raises(ValueError, match="Unsupported currency"):
            service.convert_to_base_currency(100.0, "GBP")

    def test_custom_rates(self):
        custom_rates = {
            "BRL": Decimal("1.0"),
            "USD": Decimal("6.0"),
        }
        service = TransformService(currency_rates=custom_rates)

        result = service.convert_to_base_currency(100.0, "USD")
        assert result == 600.0

    def test_add_base_amount_brl(self):
        service = TransformService()
        transaction = {"id": "tx_001", "amount": 100.0, "currency": "BRL"}

        result = service.convert_transaction_amount(transaction)

        assert result["amount"] == 100.0
        assert result["amount_base"] == 100.0
        assert result["id"] == "tx_001"

    def test_add_base_amount_usd(self):
        service = TransformService()
        transaction = {"id": "tx_002", "amount": 50.0, "currency": "USD"}

        result = service.convert_transaction_amount(transaction)

        assert result["amount"] == 50.0
        assert result["amount_base"] == 250.0
        assert result["currency"] == "USD"
