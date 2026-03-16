import os
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, insert
from sqlalchemy.orm import scoped_session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.config import Config
from app.domain.repositories.schema import metadata, t_users
from app.host.api.main import create_app, register_app


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    original_env = os.environ.copy()
    test_env = {
        "APP_NAME": "cialdnb-test",
        "DEBUG": "false",
        "LOG_LEVEL": "INFO",
        "INPUT_DIR": "app/data/input",
        "MYSQL_HOST": "localhost",
        "MYSQL_PORT": "3306",
        "MYSQL_USER": "test",
        "MYSQL_PASSWORD": "test",
        "MYSQL_DB": ":memory:",
        "DB_POOL_SIZE": "5",
        "DB_MAX_OVERFLOW": "10",
        "DB_POOL_TIMEOUT": "30",
        "DB_POOL_RECYCLE": "3600",
    }

    os.environ.update(test_env)

    yield

    os.environ.clear()
    os.environ.update(original_env)


@pytest.fixture(scope="session")
def test_config():
    config = Config()
    config.mysql.mysql_host = "localhost"
    config.mysql.mysql_db = ":memory:"
    config.ingest.input_dir = "tests/fixtures/data"
    return config


@pytest.fixture(scope="function")
def in_memory_db():

    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    # Enable foreign key constraints in SQLite
    @event.listens_for(engine, "connect")
    def set_sqlite_pragma(dbapi_conn, connection_record):
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    metadata.create_all(engine)
    yield engine

    metadata.drop_all(engine)
    engine.dispose()


@pytest.fixture(scope="function")
def db_session_factory(in_memory_db):

    session_factory = scoped_session(
        sessionmaker(
            autocommit=False,
            autoflush=False,
            bind=in_memory_db,
        )
    )

    class TestSessionFactory:
        def __init__(self, session_factory):
            self._session_factory = session_factory

        def session(self):
            return self._session_factory()

        def remove(self):
            self._session_factory.remove()

    yield TestSessionFactory(session_factory)

    session_factory.remove()


@pytest.fixture(scope="function")
def client(db_session_factory):
    app = create_app()
    app = register_app(app)
    app.state.db_session_factory = db_session_factory

    return TestClient(app)


@pytest.fixture
def sample_transaction_data():
    return {
        "id": "tx_001",
        "user_id": "u_123",
        "amount": 150.00,
        "currency": "BRL",
        "timestamp": datetime(2024, 1, 15, 10, 30, 0),
        "status": "completed",
    }


@pytest.fixture
def sample_user_data():
    return {
        "id": "u_123",
        "name": "João Silva",
        "email": "joao@email.com",
        "created_at": datetime(2023, 6, 1),
        "tier": "premium",
    }


@pytest.fixture
def temp_data_dir(tmp_path):
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    return data_dir


@pytest.fixture
def sample_csv_file(temp_data_dir):
    csv_file = temp_data_dir / "users.csv"
    csv_content = """user_id,name,email,created_at,tier
u_123,João Silva,joao@email.com,2023-06-01,premium
u_456,Maria Santos,maria@email.com,2023-08-15,free
"""
    csv_file.write_text(csv_content)
    return csv_file


@pytest.fixture
def insert_test_users(db_session_factory):
    users = [
        {
            "id": "u_123",
            "name": "Test User 123",
            "email": "u123@test.com",
            "tier": "premium",
            "created_at": datetime(2023, 6, 1),
        },
        {
            "id": "u_456",
            "name": "Test User 456",
            "email": "u456@test.com",
            "tier": "free",
            "created_at": datetime(2023, 8, 15),
        },
    ]

    session = db_session_factory.session()
    session.execute(insert(t_users), users)
    session.commit()

    return users


@pytest.fixture
def sample_json_file(temp_data_dir):
    """Create a sample JSON file for testing"""
    import json

    json_file = temp_data_dir / "transactions.json"
    json_data = [
        {
            "id": "tx_001",
            "user_id": "u_123",
            "amount": 150.00,
            "currency": "BRL",
            "timestamp": "2024-01-15T10:30:00",
            "status": "completed",
        },
        {
            "id": "tx_002",
            "user_id": "u_456",
            "amount": 75.50,
            "currency": "USD",
            "timestamp": "2024-01-15T11:45:00",
            "status": "pending",
        },
    ]
    json_file.write_text(json.dumps(json_data, indent=2))
    return json_file
