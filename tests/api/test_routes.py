"""API endpoint tests"""

import json
import tempfile
from datetime import datetime
from pathlib import Path

from sqlalchemy import insert

from app.domain.repositories.schema import t_transactions, t_users


class TestHealthEndpoint:
    """Test health check endpoint"""

    def test_health_check(self, client):
        """Test GET /health returns 200"""
        response = client.get("/health")

        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestSummaryEndpoint:
    def test_get_summary_with_date(self, client, db_session_factory):
        db_session_factory.session().execute(
            insert(t_users),
            {
                "id": "u_123",
                "name": "Test User",
                "email": "test@test.com",
                "created_at": datetime.now(),
                "tier": "premium",
            },
        )

        db_session_factory.session().execute(
            insert(t_transactions),
            {
                "id": "tx_001",
                "user_id": "u_123",
                "amount": 100.0,
                "amount_base": 100.0,
                "currency": "BRL",
                "timestamp": datetime(2024, 1, 15, 10, 0),
                "status": "completed",
            },
        )
        db_session_factory.session().commit()

        response = client.get("/summary?date=2024-01-15")

        assert response.status_code == 200
        data = response.json()
        assert "daily_summary" in data

    def test_get_summary_invalid_date_format(self, client):
        response = client.get("/summary?date=invalid-date")

        assert response.status_code == 400


class TestTransactionsEndpoint:
    def test_list_transactions_empty(self, client):
        response = client.get("/transactions")

        assert response.status_code == 200
        data = response.json()
        assert "transactions" in data

    def test_list_transactions_with_data(self, client, db_session_factory, insert_test_users):
        db_session_factory.session().execute(
            insert(t_transactions),
            [
                {
                    "id": f"tx_{i}",
                    "user_id": "u_123",
                    "amount": float(i * 100),
                    "amount_base": float(i * 100),
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 15, 10, i),
                    "status": "completed",
                }
                for i in range(5)
            ],
        )
        db_session_factory.session().commit()

        response = client.get("/transactions")

        assert response.status_code == 200
        data = response.json()
        assert "transactions" in data

    def test_get_transaction_by_id(self, client, db_session_factory, insert_test_users):
        db_session_factory.session().execute(
            insert(t_transactions),
            {
                "id": "tx_001",
                "user_id": "u_123",
                "amount": 100.0,
                "amount_base": 100.0,
                "currency": "BRL",
                "timestamp": datetime(2024, 1, 15, 10, 0),
                "status": "completed",
            },
        )
        db_session_factory.session().commit()

        response = client.get("/transactions/tx_001")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == "tx_001"
        assert data["amount"] == 100.0

    def test_get_transaction_not_found(self, client):
        response = client.get("/transactions/nonexistent")

        assert response.status_code == 404


class TestUsersEndpoint:
    def test_get_user_stats(self, client, db_session_factory):
        db_session_factory.session().execute(
            insert(t_users),
            {
                "id": "u_123",
                "name": "Test User",
                "email": "test@test.com",
                "created_at": datetime.now(),
                "tier": "premium",
            },
        )

        db_session_factory.session().execute(
            insert(t_transactions),
            [
                {
                    "id": "tx_001",
                    "user_id": "u_123",
                    "amount": 100.0,
                    "amount_base": 100.0,
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 15),
                    "status": "completed",
                },
                {
                    "id": "tx_002",
                    "user_id": "u_123",
                    "amount": 200.0,
                    "amount_base": 200.0,
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 16),
                    "status": "completed",
                },
            ],
        )
        db_session_factory.session().commit()

        response = client.get("/users/u_123/stats")

        assert response.status_code == 200
        data = response.json()
        assert data["user_id"] == "u_123"
        assert data["transaction_count"] == 2
        assert data["total_amount"] == 300.0
        assert data["average_amount"] == 150.0

    def test_get_user_stats_not_found(self, client):
        response = client.get("/users/nonexistent/stats")

        assert response.status_code == 404


class TestIngestEndpoint:
    def test_trigger_ingest_with_valid_files(self, client, monkeypatch):
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_path = Path(tmpdir)

            # Create users.csv
            users_csv = temp_path / "users.csv"
            users_csv.write_text(
                "user_id,name,email,created_at,tier\n"
                "u_test_123,João Silva,joao@email.com,2023-06-01,premium\n"
                "u_test_456,Maria Santos,maria@email.com,2023-08-15,free\n"
            )

            # Create transactions.json
            transactions_json = temp_path / "transactions.json"
            transactions_data = [
                {
                    "id": "tx_test_001",
                    "user_id": "u_test_123",
                    "amount": 150.00,
                    "currency": "BRL",
                    "timestamp": "2024-01-15T10:30:00Z",
                    "status": "completed",
                },
                {
                    "id": "tx_test_002",
                    "user_id": "u_test_456",
                    "amount": 75.50,
                    "currency": "BRL",
                    "timestamp": "2024-01-15T11:45:00Z",
                    "status": "pending",
                },
            ]
            transactions_json.write_text(json.dumps(transactions_data, indent=2))

            monkeypatch.setenv("INPUT_DIR", str(temp_path))
            response = client.post("/ingest")

            assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
            data = response.json()
            assert isinstance(data, list), f"Expected list, got {type(data)}"
            assert len(data) == 2, f"Expected 2 results, got {len(data)}"

            for result in data:
                assert "source" in result, "Missing 'source' field"
                assert "total_records" in result, "Missing 'total_records' field"
                assert "successful_records" in result, "Missing 'successful_records' field"
                assert "failed_records" in result, "Missing 'failed_records' field"
                assert "timestamp" in result, "Missing 'timestamp' field"

                assert result["successful_records"] > 0, f"No records ingested for {result['source']}"

    def test_trigger_ingest_empty_directory(self, client, monkeypatch):
        with tempfile.TemporaryDirectory() as tmpdir:
            monkeypatch.setenv("INPUT_DIR", tmpdir)
            response = client.post("/ingest")

            assert response.status_code == 200

            data = response.json()
            assert isinstance(data, list)
            assert len(data) == 0
