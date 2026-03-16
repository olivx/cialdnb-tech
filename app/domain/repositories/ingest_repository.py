import logging
from abc import ABC, abstractmethod
from dataclasses import asdict
from datetime import datetime

from sqlalchemy import func, insert, select
from sqlalchemy.exc import IntegrityError as SqlAlchemyIntegrityError

from app.domain.entities.models import IngestResult, Transaction, User
from app.domain.entities.schema import (
    DailySummary,
    TierSummary,
    UserSummary,
)
from app.domain.erros.commom import IntegrityError
from app.domain.repositories.schema import t_ingest_results, t_transactions, t_users
from app.domain.repositories.session import MySqlSessionFactory
from app.host.api.schema import Pagination, UserStatsSchema

logger = logging.getLogger(__name__)


class IngestBaseRepository(ABC):
    def __init__(self, db_session_factory: MySqlSessionFactory):
        self._db_session_factory = db_session_factory

    @abstractmethod
    def bulk_insert(self, records): ...

    def commit(self) -> None:
        try:
            self._db_session_factory.session().commit()
        except SqlAlchemyIntegrityError as exc:
            raise IntegrityError(
                {"code": "INTEGRITY_ERROR", "error": f"{self.__class__.__name__} already exists."}
            ) from exc

    def rollback(self) -> None:
        self._db_session_factory.session().rollback()

    def flush(self) -> None:
        self._db_session_factory.session().flush()


class TransactionRepository(IngestBaseRepository):
    def bulk_insert(self, records: list[Transaction]):
        if not records:
            return

        session = self._db_session_factory.session()
        try:
            session.execute(insert(t_transactions), records)
        except SqlAlchemyIntegrityError as e:
            # If still fails, log and re-raise
            logger.error(f"Failed to insert transactions: {e}")
            raise

    def get_daily_summary(self, timestamp: datetime) -> DailySummary | None:
        target_date = timestamp.date() if isinstance(timestamp, datetime) else timestamp

        statement = (
            select(
                func.date(t_transactions.c.timestamp).label("date"),
                func.count(t_transactions.c.id).label("count"),
                func.sum(t_transactions.c.amount_base).label("total_amount"),
            )
            .where(func.date(t_transactions.c.timestamp) == target_date)
            .group_by(func.date(t_transactions.c.timestamp))
        )

        result = self._db_session_factory.session().execute(statement).first()

        if result:
            return DailySummary(date=result.date, count=result.count, total_amount=result.total_amount)
        return None

    def list_transactions(self, limit: int = 100, offset: int = 0) -> Pagination:
        if limit <= 0:
            raise ValueError("limit must be greater than 0")

        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        session = self._db_session_factory.session()

        total_statement = select(func.count()).select_from(t_transactions)
        total = session.execute(total_statement).scalar_one()

        statement = select(t_transactions).limit(limit).offset(offset)
        rows = session.execute(statement).fetchall()

        results = [
            asdict(
                Transaction(
                    id=row.id,
                    user_id=row.user_id,
                    amount=row.amount,
                    amount_base=row.amount_base,
                    currency=row.currency,
                    timestamp=row.timestamp,
                    status=row.status,
                    created_at=row.created_at,
                )
            )
            for row in rows
        ]

        page = (offset // limit) + 1

        return Pagination(
            page=page,
            size=limit,
            total=total,
            results=results,
        )

    def get(self, transaction_id: str) -> Transaction | None:
        statement = select(t_transactions).where(t_transactions.c.id == transaction_id)
        result = self._db_session_factory.session().execute(statement).first()

        if result:
            return Transaction(
                id=result.id,
                user_id=result.user_id,
                amount=result.amount,
                amount_base=result.amount_base,
                currency=result.currency,
                timestamp=result.timestamp,
                status=result.status,
                created_at=result.created_at,
            )
        return None


class UserRepository(IngestBaseRepository):
    def bulk_insert(self, records: list[User]):
        if not records:
            return

        session = self._db_session_factory.session()

        try:
            session.execute(insert(t_users), records)
        except SqlAlchemyIntegrityError as e:
            # If still fails, log and re-raise
            logger.error(f"Failed to insert users: {e}")
            raise

    def get_tier_summary(self, timestamp: datetime) -> list[TierSummary]:
        target_date = timestamp.date() if isinstance(timestamp, datetime) else timestamp

        statement = (
            select(
                t_users.c.tier,
                func.count(t_transactions.c.id).label("count"),
                func.sum(t_transactions.c.amount_base).label("total"),
            )
            .select_from(t_transactions)
            .join(t_users, t_transactions.c.user_id == t_users.c.id)
            .where(func.date(t_transactions.c.timestamp) == target_date)
            .group_by(t_users.c.tier)
        )

        results = self._db_session_factory.session().execute(statement).fetchall()

        return [TierSummary(tier=row.tier, count=row.count, total=row.total) for row in results]

    def get_top_users(self, timestamp: datetime, limit: int = 5) -> list[UserSummary]:
        target_date = timestamp.date() if isinstance(timestamp, datetime) else timestamp

        statement = (
            select(t_users.c.id.label("user_id"), t_users.c.name, func.sum(t_transactions.c.amount_base).label("total"))
            .select_from(t_transactions)
            .join(t_users, t_transactions.c.user_id == t_users.c.id)
            .where(func.date(t_transactions.c.timestamp) == target_date)
            .group_by(t_users.c.id, t_users.c.name)
            .order_by(func.sum(t_transactions.c.amount_base).desc())
            .limit(limit)
        )

        results = self._db_session_factory.session().execute(statement).fetchall()

        return [UserSummary(user_id=row.user_id, name=row.name, total=row.total) for row in results]

    def get_user_stats(self, user_id: str) -> UserStatsSchema | None:
        statement = (
            select(
                t_users.c.id.label("user_id"),
                t_users.c.name,
                t_users.c.email,
                t_users.c.tier,
                func.count(t_transactions.c.id).label("transaction_count"),
                func.coalesce(func.sum(t_transactions.c.amount_base), 0).label("total_amount"),
                func.coalesce(func.avg(t_transactions.c.amount_base), 0).label("average_amount"),
                func.max(t_transactions.c.timestamp).label("last_transaction_at"),
            )
            .select_from(t_users)
            .outerjoin(
                t_transactions,
                t_transactions.c.user_id == t_users.c.id,
            )
            .where(t_users.c.id == user_id)
            .group_by(
                t_users.c.id,
                t_users.c.name,
                t_users.c.email,
                t_users.c.tier,
            )
        )

        result = self._db_session_factory.session().execute(statement).first()

        if result:
            return UserStatsSchema(
                user_id=result.user_id,
                name=result.name,
                email=result.email,
                tier=result.tier,
                transaction_count=result.transaction_count,
                total_amount=result.total_amount,
                average_amount=result.average_amount,
                last_transaction_at=result.last_transaction_at,
            )
        return None


class IngestResultRepository:
    def __init__(self, db_session_factory: MySqlSessionFactory):
        self._db_session_factory = db_session_factory

    def get_by_source(self, source: str) -> IngestResult | None:
        statement = select(t_ingest_results).where(t_ingest_results.c.source == source)
        result = self._db_session_factory.session().execute(statement).first()

        if result:
            return IngestResult(
                id=result.id,
                source=result.source,
                total_records=int(result.total_records),
                successful_records=int(result.successful_records),
                failed_records=int(result.failed_records),
                timestamp=result.timestamp,
                errors=result.errors,
                created_at=result.created_at,
            )
        return None

    def add(self, ingest_result: IngestResult) -> None:
        self._db_session_factory.session().add(ingest_result)

    def commit(self) -> None:
        try:
            self._db_session_factory.session().commit()
        except SqlAlchemyIntegrityError as exc:
            raise IntegrityError(
                {"code": "INTEGRITY_ERROR", "error": f"{self.__class__.__name__} already exists."}
            ) from exc

    def rollback(self) -> None:
        self._db_session_factory.session().rollback()

    def flush(self) -> None:
        self._db_session_factory.session().flush()
