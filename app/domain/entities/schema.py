from datetime import datetime

from pydantic import AliasChoices, BaseModel, Field

from app.domain.entities.models import Tier, TransactionStatus


class IngestTransaction(BaseModel):
    id: str
    user_id: str
    amount: float
    currency: str
    timestamp: datetime
    status: TransactionStatus
    created_at: datetime = datetime.now()


class IngestUser(BaseModel):
    id: str = Field(validation_alias=AliasChoices("id", "user_id"))
    name: str
    email: str
    created_at: datetime
    tier: Tier


class IngestResult(BaseModel):
    source: str
    total_records: int
    successful_records: int
    failed_records: int
    timestamp: datetime
    errors: str | None = None
    duration: float | None = None


class DailySummary(BaseModel):
    date: datetime
    count: int
    total_amount: float


class TierSummary(BaseModel):
    tier: Tier
    count: int
    total: float


class UserSummary(BaseModel):
    user_id: str
    name: str
    total: float


class IngestSummary(BaseModel):
    daily_summary: list[DailySummary] | None
    tier_summary: list[TierSummary] | None
    top_users: list[UserSummary] | None
