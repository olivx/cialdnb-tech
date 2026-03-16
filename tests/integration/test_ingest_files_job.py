import json
import tempfile
from pathlib import Path

import pytest
from sqlalchemy import func, select

from app.config import IngestConfig
from app.domain.repositories.schema import t_transactions, t_users
from app.host.job.insgest_files import IngestFilesJob


@pytest.fixture
def temp_input_dir():
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_path = Path(tmpdir)

        # Create users.csv
        users_csv = temp_path / "users.csv"
        users_csv.write_text(
            "user_id,name,email,created_at,tier\n"
            "u_123,João Silva,joao@email.com,2023-06-01,premium\n"
            "u_456,Maria Santos,maria@email.com,2023-08-15,free\n"
        )

        # Create transactions.json
        transactions_json = temp_path / "transactions.json"
        transactions_data = [
            {
                "id": "tx_001",
                "user_id": "u_123",
                "amount": 150.00,
                "currency": "BRL",
                "timestamp": "2024-01-15T10:30:00Z",
                "status": "completed",
            },
            {
                "id": "tx_002",
                "user_id": "u_456",
                "amount": 75.50,
                "currency": "BRL",
                "timestamp": "2024-01-15T11:45:00Z",
                "status": "pending",
            },
        ]
        transactions_json.write_text(json.dumps(transactions_data, indent=2))

        yield str(temp_path)


@pytest.fixture
def temp_input_dir_transactions_first():
    with tempfile.TemporaryDirectory() as tmpdir:
        temp_path = Path(tmpdir)

        transactions_json = temp_path / "transactions.json"
        transactions_data = [
            {
                "id": "tx_001",
                "user_id": "u_123",
                "amount": 150.00,
                "currency": "BRL",
                "timestamp": "2024-01-15T10:30:00Z",
                "status": "completed",
            },
        ]
        transactions_json.write_text(json.dumps(transactions_data, indent=2))

        users_csv = temp_path / "users.csv"
        users_csv.write_text("user_id,name,email,created_at,tier\nu_123,João Silva,joao@email.com,2023-06-01,premium\n")

        yield str(temp_path)


class TestIngestFilesJob:

    def test_execute_processes_users_before_transactions(self, db_session_factory, temp_input_dir):
        config = IngestConfig(input_dir=temp_input_dir)
        job = IngestFilesJob(db_session_factory, config)

        results = job.execute()

        assert len(results) == 2

        session = db_session_factory.session()
        user_count = session.execute(select(func.count()).select_from(t_users)).scalar()
        assert user_count == 2

        transaction_count = session.execute(select(func.count()).select_from(t_transactions)).scalar()
        assert transaction_count == 2

    def test_execute_with_foreign_key_dependency(self, db_session_factory, temp_input_dir_transactions_first):
        config = IngestConfig(input_dir=temp_input_dir_transactions_first)
        job = IngestFilesJob(db_session_factory, config)

        results = job.execute()
        assert len(results) == 2

        for result in results:
            assert result.failed_records == 0
            assert result.errors is None

    def test_execute_transaction_with_nonexistent_user(self, db_session_factory):
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_path = Path(tmpdir)

            users_csv = temp_path / "users.csv"
            users_csv.write_text(
                "user_id,name,email,created_at,tier\nu_123,João Silva,joao@email.com,2023-06-01,premium\n"
            )

            transactions_json = temp_path / "transactions.json"
            transactions_data = [
                {
                    "id": "tx_999",
                    "user_id": "u_999_nonexistent",
                    "amount": 100.00,
                    "currency": "BRL",
                    "timestamp": "2024-01-15T12:00:00Z",
                    "status": "completed",
                },
            ]
            transactions_json.write_text(json.dumps(transactions_data, indent=2))

            config = IngestConfig(input_dir=str(temp_path))
            job = IngestFilesJob(db_session_factory, config)

            results = job.execute()

            assert len(results) == 2

            tx_result = next((r for r in results if "transactions" in r.source), None)
            assert tx_result is not None

            assert tx_result.failed_records > 0

    def test_validate_file_success(self, db_session_factory, temp_input_dir):
        config = IngestConfig(input_dir=temp_input_dir)
        job = IngestFilesJob(db_session_factory, config)

        users_file = Path(temp_input_dir) / "users.csv"
        assert job.validate_file(users_file) is True

        transactions_file = Path(temp_input_dir) / "transactions.json"
        assert job.validate_file(transactions_file) is True

    def test_validate_file_unsupported_format(self, db_session_factory, temp_input_dir):
        config = IngestConfig(input_dir=temp_input_dir)
        job = IngestFilesJob(db_session_factory, config)

        unsupported_file = Path(temp_input_dir) / "data.xml"
        unsupported_file.write_text("<data></data>")

        assert job.validate_file(unsupported_file) is False

    def test_validate_file_nonexistent(self, db_session_factory):
        config = IngestConfig(input_dir="/tmp")
        job = IngestFilesJob(db_session_factory, config)

        nonexistent_file = Path("/tmp/nonexistent_file.csv")
        assert job.validate_file(nonexistent_file) is False

    def test_setup_service_csv(self, db_session_factory, temp_input_dir):
        config = IngestConfig(input_dir=temp_input_dir)
        job = IngestFilesJob(db_session_factory, config)

        users_file = Path(temp_input_dir) / "users.csv"
        service = job.setup_service(users_file)

        assert service is not None
        assert service.repository is not None
        assert service.schema is not None
        assert service.reader is not None

    def test_setup_service_json(self, db_session_factory, temp_input_dir):
        config = IngestConfig(input_dir=temp_input_dir)
        job = IngestFilesJob(db_session_factory, config)

        transactions_file = Path(temp_input_dir) / "transactions.json"
        service = job.setup_service(transactions_file)

        assert service is not None
        assert service.repository is not None
        assert service.schema is not None
        assert service.reader is not None

    def test_setup_service_unsupported_extension(self, db_session_factory, temp_input_dir):
        config = IngestConfig(input_dir=temp_input_dir)
        job = IngestFilesJob(db_session_factory, config)

        xml_file = Path(temp_input_dir) / "users.xml"
        xml_file.write_text("<users></users>")

        with pytest.raises(ValueError, match="Unsupported file extension"):
            job.setup_service(xml_file)

    def test_execute_empty_directory(self, db_session_factory):
        with tempfile.TemporaryDirectory() as tmpdir:
            config = IngestConfig(input_dir=tmpdir)
            job = IngestFilesJob(db_session_factory, config)

            results = job.execute()
            assert len(results) == 0

    def test_execute_invalid_directory(self, db_session_factory):
        config = IngestConfig(input_dir="/nonexistent/directory")
        job = IngestFilesJob(db_session_factory, config)

        with pytest.raises(ValueError, match="Invalid input directory"):
            job.execute()
