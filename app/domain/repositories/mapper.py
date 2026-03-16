"""
ORM Mapper for dataclass entities to SQLAlchemy tables.

Maps domain entities (dataclasses) to database tables using SQLAlchemy's imperative mapping.
"""

from sqlalchemy.orm import registry

from app.domain.entities.models import IngestResult, Transaction, User
from app.domain.repositories.schema import t_ingest_results, t_transactions, t_users

mapper_registry = registry()


def init_mappers() -> None:
    mapper_registry.map_imperatively(
        User,
        t_users,
        properties={
            "id": t_users.c.id,
            "name": t_users.c.name,
            "email": t_users.c.email,
            "tier": t_users.c.tier,
            "created_at": t_users.c.created_at,
        },
    )

    mapper_registry.map_imperatively(
        Transaction,
        t_transactions,
        properties={
            "id": t_transactions.c.id,
            "user_id": t_transactions.c.user_id,
            "amount": t_transactions.c.amount,
            "amount_base": t_transactions.c.amount_base,
            "currency": t_transactions.c.currency,
            "timestamp": t_transactions.c.timestamp,
            "status": t_transactions.c.status,
            "created_at": t_transactions.c.created_at,
        },
    )

    mapper_registry.map_imperatively(
        IngestResult,
        t_ingest_results,
        properties={
            "id": t_ingest_results.c.id,
            "source": t_ingest_results.c.source,
            "total_records": t_ingest_results.c.total_records,
            "successful_records": t_ingest_results.c.successful_records,
            "failed_records": t_ingest_results.c.failed_records,
            "timestamp": t_ingest_results.c.timestamp,
            "errors": t_ingest_results.c.errors,
            "created_at": t_ingest_results.c.created_at,
        },
    )
