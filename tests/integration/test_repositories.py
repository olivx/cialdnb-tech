"""Integration tests for repositories"""

from datetime import date, datetime
from uuid import uuid4

from sqlalchemy import insert

from app.domain.entities.models import IngestResult
from app.domain.repositories.ingest_repository import (
    IngestResultRepository,
    TransactionRepository,
    UserRepository,
)
from app.domain.repositories.schema import t_ingest_results, t_transactions, t_users


class TestTransactionRepository:

    def test_bulk_insert_transactions(self, db_session_factory, insert_test_users):
        repository = TransactionRepository(db_session_factory)

        records = [
            {
                "id": "tx_001",
                "user_id": "u_123",
                "amount": 100.0,
                "amount_base": 100.0,
                "currency": "BRL",
                "timestamp": datetime(2024, 1, 15, 10, 30),
                "status": "completed",
            },
            {
                "id": "tx_002",
                "user_id": "u_456",
                "amount": 50.0,
                "amount_base": 250.0,
                "currency": "USD",
                "timestamp": datetime(2024, 1, 15, 11, 45),
                "status": "pending",
            },
        ]

        repository.bulk_insert(records)
        repository.commit()

        result = db_session_factory.session().execute(t_transactions.select()).fetchall()

        assert len(result) == 2

    def test_get_transaction_by_id(self, db_session_factory, insert_test_users):
        repository = TransactionRepository(db_session_factory)

        db_session_factory.session().execute(
            insert(t_transactions),
            {
                "id": "tx_001",
                "user_id": "u_123",
                "amount": 100.0,
                "amount_base": 100.0,
                "currency": "BRL",
                "timestamp": datetime(2024, 1, 15, 10, 30),
                "status": "completed",
            },
        )
        db_session_factory.session().commit()

        transaction = repository.get("tx_001")

        assert transaction is not None
        assert transaction.id == "tx_001"
        assert transaction.amount == 100.0

    def test_get_nonexistent_transaction(self, db_session_factory):
        repository = TransactionRepository(db_session_factory)

        transaction = repository.get("nonexistent")

        assert transaction is None

    def test_list_transactions_pagination(self, db_session_factory, insert_test_users):
        repository = TransactionRepository(db_session_factory)

        records = [
            {
                "id": f"tx_{i:03d}",
                "user_id": "u_123",
                "amount": float(i * 10),
                "amount_base": float(i * 10),
                "currency": "BRL",
                "timestamp": datetime(2024, 1, 15, 10, i),
                "status": "completed",
            }
            for i in range(15)
        ]

        repository.bulk_insert(records)
        repository.commit()

        page1 = repository.list_transactions(limit=5, offset=0)
        assert page1.total == 15
        assert page1.page == 1
        assert page1.size == 5
        assert len(page1.results) == 5

        page2 = repository.list_transactions(limit=5, offset=5)
        assert page2.page == 2
        assert len(page2.results) == 5

    def test_get_daily_summary(self, db_session_factory, insert_test_users):
        repository = TransactionRepository(db_session_factory)

        target_date = date(2024, 1, 15)
        records = [
            {
                "id": f"tx_{i}",
                "user_id": "u_123",
                "amount": 100.0,
                "amount_base": 100.0,
                "currency": "BRL",
                "timestamp": datetime(2024, 1, 15, 10, i),
                "status": "completed",
            }
            for i in range(3)
        ]

        repository.bulk_insert(records)
        repository.commit()

        summary = repository.get_daily_summary(target_date)

        assert summary is not None
        assert summary.count == 3
        assert summary.total_amount == 300.0


class TestUserRepository:

    def test_bulk_insert_users(self, db_session_factory):
        repository = UserRepository(db_session_factory)

        records = [
            {
                "id": "u_123",
                "name": "João Silva",
                "email": "joao@test.com",
                "created_at": datetime(2023, 6, 1),
                "tier": "premium",
            },
            {
                "id": "u_456",
                "name": "Maria Santos",
                "email": "maria@test.com",
                "created_at": datetime(2023, 8, 15),
                "tier": "free",
            },
        ]

        repository.bulk_insert(records)
        repository.commit()

        result = db_session_factory.session().execute(t_users.select()).fetchall()

        assert len(result) == 2

    def test_get_tier_summary(self, db_session_factory):
        db_session_factory.session().execute(
            insert(t_users),
            [
                {
                    "id": "u_123",
                    "name": "User 1",
                    "email": "u1@test.com",
                    "created_at": datetime.now(),
                    "tier": "premium",
                },
                {
                    "id": "u_456",
                    "name": "User 2",
                    "email": "u2@test.com",
                    "created_at": datetime.now(),
                    "tier": "free",
                },
            ],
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
                    "timestamp": datetime(2024, 1, 15, 10, 0),
                    "status": "completed",
                },
                {
                    "id": "tx_002",
                    "user_id": "u_123",
                    "amount": 200.0,
                    "amount_base": 200.0,
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 15, 11, 0),
                    "status": "completed",
                },
                {
                    "id": "tx_003",
                    "user_id": "u_456",
                    "amount": 50.0,
                    "amount_base": 50.0,
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 15, 12, 0),
                    "status": "completed",
                },
            ],
        )
        db_session_factory.session().commit()

        repository = UserRepository(db_session_factory)
        summary = repository.get_tier_summary(datetime(2024, 1, 15))

        assert len(summary) == 2
        premium = [s for s in summary if s.tier == "premium"][0]
        assert premium.count == 2
        assert premium.total == 300.0

    def test_get_top_users(self, db_session_factory):
        db_session_factory.session().execute(
            insert(t_users),
            [
                {
                    "id": f"u_{i}",
                    "name": f"User {i}",
                    "email": f"u{i}@test.com",
                    "created_at": datetime.now(),
                    "tier": "free",
                }
                for i in range(3)
            ],
        )

        db_session_factory.session().execute(
            insert(t_transactions),
            [
                {
                    "id": "tx_001",
                    "user_id": "u_0",
                    "amount": 1000.0,
                    "amount_base": 1000.0,
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 15),
                    "status": "completed",
                },
                {
                    "id": "tx_002",
                    "user_id": "u_1",
                    "amount": 500.0,
                    "amount_base": 500.0,
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 15),
                    "status": "completed",
                },
                {
                    "id": "tx_003",
                    "user_id": "u_2",
                    "amount": 200.0,
                    "amount_base": 200.0,
                    "currency": "BRL",
                    "timestamp": datetime(2024, 1, 15),
                    "status": "completed",
                },
            ],
        )
        db_session_factory.session().commit()

        repository = UserRepository(db_session_factory)
        top_users = repository.get_top_users(datetime(2024, 1, 15), limit=2)

        assert len(top_users) == 2
        assert top_users[0].user_id == "u_0"
        assert top_users[0].total == 1000.0
        assert top_users[1].user_id == "u_1"

    def test_get_user_stats(self, db_session_factory):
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

        repository = UserRepository(db_session_factory)
        stats = repository.get_user_stats("u_123")

        assert stats is not None
        assert stats.transaction_count == 2
        assert stats.total_amount == 300.0
        assert stats.average_amount == 150.0


class TestIngestResultRepository:

    def test_add_ingest_result(self, db_session_factory):
        repository = IngestResultRepository(db_session_factory)

        ingest_result = IngestResult(
            id=str(uuid4()),
            source="test_file.json",
            total_records=25,
            successful_records=20,
            failed_records=5,
            timestamp=datetime(2024, 1, 15, 14, 30),
            errors="Test error message",
        )

        repository.add(ingest_result)
        repository.commit()

        result = db_session_factory.session().execute(t_ingest_results.select()).fetchall()

        assert len(result) == 1
        assert result[0].source == "test_file.json"
        assert result[0].total_records == 25
        assert result[0].successful_records == 20
        assert result[0].failed_records == 5

    def test_get_by_source_found(self, db_session_factory):
        repository = IngestResultRepository(db_session_factory)

        ingest_result = IngestResult(
            id=str(uuid4()),
            source="unique_source.json",
            total_records=100,
            successful_records=95,
            failed_records=5,
            timestamp=datetime(2024, 1, 15, 10, 30),
            errors=None,
        )

        repository.add(ingest_result)
        repository.commit()

        result = repository.get_by_source("unique_source.json")

        assert result is not None
        assert result.source == "unique_source.json"
        assert result.total_records == 100
        assert result.successful_records == 95

    def test_get_by_source_not_found(self, db_session_factory):
        repository = IngestResultRepository(db_session_factory)

        result = repository.get_by_source("nonexistent_source.json")

        assert result is None

    def test_commit_and_rollback(self, db_session_factory):
        repository = IngestResultRepository(db_session_factory)

        ingest_result = IngestResult(
            id=str(uuid4()),
            source="rollback_test.json",
            total_records=10,
            successful_records=10,
            failed_records=0,
            timestamp=datetime.now(),
            errors=None,
        )

        repository.add(ingest_result)
        repository.rollback()

        result = db_session_factory.session().execute(t_ingest_results.select()).fetchall()
        assert len(result) == 0

        repository.add(ingest_result)
        repository.commit()

        result = db_session_factory.session().execute(t_ingest_results.select()).fetchall()
        assert len(result) == 1

    def test_flush(self, db_session_factory):
        repository = IngestResultRepository(db_session_factory)

        ingest_result = IngestResult(
            id=str(uuid4()),
            source="flush_test.json",
            total_records=5,
            successful_records=5,
            failed_records=0,
            timestamp=datetime.now(),
            errors=None,
        )

        repository.add(ingest_result)
        repository.flush()

        repository.rollback()
        result = db_session_factory.session().execute(t_ingest_results.select()).fetchall()
        assert len(result) == 0
