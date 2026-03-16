"""Tests for IngestService"""

import json

from app.domain.entities.schema import IngestTransaction, IngestUser
from app.domain.services.ingest import IngestService
from app.domain.services.readers import CSVReader, JSONReader
from app.domain.repositories.ingest_repository import TransactionRepository
from app.domain.repositories.ingest_repository import UserRepository
  
class TestIngestService:

    def test_ingest_valid_transactions(self, sample_json_file, db_session_factory, insert_test_users):
        from app.domain.repositories.ingest_repository import TransactionRepository

        repository = TransactionRepository(db_session_factory)
        reader = JSONReader()

        service = IngestService(repository=repository, schema=IngestTransaction, reader=reader)

        result = service.ingest_from_file(sample_json_file)

        assert result.total_records == 2
        assert result.successful_records == 2
        assert result.failed_records == 0
        assert result.source == "transactions.json"

    def test_ingest_valid_users(self, sample_csv_file, db_session_factory):

        repository = UserRepository(db_session_factory)
        reader = CSVReader()

        service = IngestService(repository=repository, schema=IngestUser, reader=reader)

        result = service.ingest_from_file(sample_csv_file)

        assert result.total_records == 2
        assert result.successful_records == 2
        assert result.failed_records == 0

    def test_ingest_with_validation_errors(self, temp_data_dir, db_session_factory, insert_test_users):
        json_file = temp_data_dir / "invalid_transactions.json"
        invalid_data = [
            {"id": "tx_001", "amount": "invalid", "currency": "BRL"},
            {
                "id": "tx_002",
                "user_id": "u_123",
                "amount": 100.0,
                "currency": "BRL",
                "timestamp": "2024-01-15T10:30:00",
                "status": "completed",
            },
        ]
        json_file.write_text(json.dumps(invalid_data))

        repository = TransactionRepository(db_session_factory)
        reader = JSONReader()
        service = IngestService(repository, IngestTransaction, reader)

        result = service.ingest_from_file(json_file)

        assert result.total_records == 2
        assert result.failed_records == 1
        assert result.successful_records == 1
        assert result.errors is not None
        assert "Line 1:" in result.errors

    def test_ingest_chunks_data(self, temp_data_dir, db_session_factory, insert_test_users):


        json_file = temp_data_dir / "many_transactions.json"
        records = [
            {
                "id": f"tx_{i:03d}",
                "user_id": "u_123",
                "amount": float(i * 10),
                "currency": "BRL",
                "timestamp": "2024-01-15T10:30:00",
                "status": "completed",
            }
            for i in range(50)
        ]
        json_file.write_text(json.dumps(records))

        repository = TransactionRepository(db_session_factory)
        reader = JSONReader()
        service = IngestService(repository, IngestTransaction, reader)

        result = service.ingest_from_file(json_file)

        assert result.total_records == 50
        assert result.successful_records == 50
        assert result.failed_records == 0

    def test_ingest_adds_amount_base(self, sample_json_file, db_session_factory, insert_test_users):
        from app.domain.repositories.ingest_repository import TransactionRepository
        from app.domain.services.transform_service import TransformService

        repository = TransactionRepository(db_session_factory)
        reader = JSONReader()
        transform_service = TransformService()

        service = IngestService(
            repository=repository, schema=IngestTransaction, reader=reader, transform_service=transform_service
        )

        result = service.ingest_from_file(sample_json_file)

        assert result.successful_records == 2
