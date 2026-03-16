"""Tests for CSV and JSON readers"""

import pytest
import json

from app.domain.services.readers import CSVReader, JSONReader


class TestCSVReader:

    def test_read_csv_file(self, sample_csv_file):
        reader = CSVReader()
        chunks = list(reader.iter_chunks(sample_csv_file, chunk_size=10))

        assert len(chunks) == 1
        assert len(chunks[0]) == 2
        assert chunks[0][0]["user_id"] == "u_123"
        assert chunks[0][0]["name"] == "João Silva"
        assert chunks[0][1]["user_id"] == "u_456"

    def test_read_csv_in_chunks(self, temp_data_dir):
        csv_file = temp_data_dir / "large_users.csv"

        rows = ["user_id,name,email,created_at,tier"]
        for i in range(5):
            rows.append(f"u_{i},User {i},user{i}@test.com,2023-01-01,free")

        csv_file.write_text("\n".join(rows))

        reader = CSVReader()
        chunks = list(reader.iter_chunks(csv_file, chunk_size=2))

        assert len(chunks) == 3
        assert len(chunks[0]) == 2
        assert len(chunks[1]) == 2
        assert len(chunks[2]) == 1

    def test_read_empty_csv(self, temp_data_dir):
        csv_file = temp_data_dir / "empty.csv"
        csv_file.write_text("user_id,name,email,created_at,tier\n")

        reader = CSVReader()
        chunks = list(reader.iter_chunks(csv_file, chunk_size=10))

        assert len(chunks) == 0


class TestJSONReader:

    def test_read_json_file(self, sample_json_file):
        reader = JSONReader()
        chunks = list(reader.iter_chunks(sample_json_file, chunk_size=10))

        assert len(chunks) == 1
        assert len(chunks[0]) == 2
        assert chunks[0][0]["id"] == "tx_001"
        assert chunks[0][0]["amount"] == 150.00
        assert chunks[0][1]["id"] == "tx_002"

    def test_read_json_in_chunks(self, temp_data_dir):

        json_file = temp_data_dir / "transactions.json"

        records = [{"id": f"tx_{i}", "amount": float(i * 10)} for i in range(5)]
        json_file.write_text(json.dumps(records))

        reader = JSONReader()
        chunks = list(reader.iter_chunks(json_file, chunk_size=2))

        assert len(chunks) == 3
        assert len(chunks[0]) == 2
        assert len(chunks[1]) == 2
        assert len(chunks[2]) == 1

    def test_read_empty_json(self, temp_data_dir):
        json_file = temp_data_dir / "empty.json"
        json_file.write_text("[]")

        reader = JSONReader()
        chunks = list(reader.iter_chunks(json_file, chunk_size=10))

        assert len(chunks) == 0

    def test_read_invalid_json(self, temp_data_dir):
        json_file = temp_data_dir / "invalid.json"
        json_file.write_text("{invalid json}")

        reader = JSONReader()

        with pytest.raises(Exception):
            list(reader.iter_chunks(json_file, chunk_size=10))
