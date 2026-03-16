from collections.abc import Iterator
from contextlib import contextmanager

from sqlalchemy import create_engine
from sqlalchemy.engine.base import Engine
from sqlalchemy.engine.url import URL
from sqlalchemy.orm import Session, scoped_session, sessionmaker

from app.config import MySqlConfig


class MySqlSessionFactory:
    def __init__(self, scoped_sess: scoped_session[Session]) -> None:
        self._scoped_session = scoped_sess

    def session(self) -> Session:
        return self._scoped_session()

    def remove(self) -> None:
        self._scoped_session.remove()


@contextmanager
def session_context_manager(db_session_factory: MySqlSessionFactory) -> Iterator[Session]:
    session = db_session_factory.session()
    try:
        yield session
    except Exception:
        session.rollback()
        raise
    finally:
        db_session_factory.remove()


class MySqlConnection:
    _engine: Engine | None = None

    def __init__(self, config: MySqlConfig) -> None:
        self._config = config

    def get_session_factory(self) -> MySqlSessionFactory:
        return MySqlSessionFactory(
            scoped_session(
                sessionmaker(
                    autocommit=False,
                    autoflush=True,
                    expire_on_commit=False,
                    bind=self.get_engine(),
                ),
            ),
        )

    def get_engine(self) -> Engine:
        if self._engine is not None:
            return self._engine

        self._engine = create_engine(
            URL.create(
                drivername="mysql+mysqldb",
                username=self._config.mysql_user,
                password=self._config.mysql_password,
                host=self._config.mysql_host,
                port=self._config.mysql_port,
                database=self._config.mysql_db,
            ),
            pool_size=self._config.db_pool_size,
            max_overflow=self._config.db_max_overflow,
            pool_recycle=self._config.db_pool_recycle,
            pool_timeout=self._config.db_pool_timeout,
        )

        return self._engine
