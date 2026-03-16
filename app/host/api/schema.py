from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.domain.entities.models import Transaction
from app.domain.entities.schema import IngestSummary, TransactionStatus


class DailySummary(BaseModel):
    date: datetime
    count: int
    total_amount: float


class TierSummary(BaseModel):
    count: int
    total: float


class UserSummary(BaseModel):
    user_id: str
    name: str
    total: float


class SummarySchema(BaseModel):
    daily_summary: list[DailySummary]
    by_tier: dict[str, TierSummary]
    top_users: list[UserSummary]

    @classmethod
    def from_entity(cls, ingest_summary: IngestSummary) -> "SummarySchema":
        by_tier = {ts.tier: TierSummary(count=ts.count, total=ts.total) for ts in ingest_summary.tier_summary}
        daily_summary = (
            [DailySummary(**ds.model_dump()) for ds in ingest_summary.daily_summary]
            if ingest_summary.daily_summary
            else []
        )
        top_users = (
            [UserSummary(**us.model_dump()) for us in ingest_summary.top_users] if ingest_summary.top_users else []
        )
        return SummarySchema(by_tier=by_tier, daily_summary=daily_summary, top_users=top_users)


class TransactionSchema(BaseModel):
    id: str
    user_id: str
    amount: float
    currency: str
    timestamp: datetime
    status: TransactionStatus

    @classmethod
    def from_entity(cls, transaction: Transaction) -> "TransactionSchema":
        return cls(
            id=transaction.id,
            user_id=transaction.user_id,
            amount=transaction.amount,
            currency=transaction.currency,
            timestamp=transaction.timestamp,
            status=transaction.status,
        )


class Pagination(BaseModel):
    page: int
    size: int
    total: int
    results: list[dict]


class UserStatsSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    name: str
    email: str
    tier: str
    transaction_count: int
    total_amount: float
    average_amount: float
    last_transaction_at: datetime | None = None
