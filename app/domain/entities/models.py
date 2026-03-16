"""
Domain entities as dataclasses.

These are pure Python dataclasses mapped to database tables via SQLAlchemy ORM.
They represent the core domain model and are persistence-aware.
"""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class TransactionStatus(StrEnum):
    PENDING = "pending"
    COMPLETED = "completed"
    FAILED = "failed"


class Tier(StrEnum):
    FREE = "free"
    BASIC = "basic"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


@dataclass
class Transaction:
    id: str
    user_id: str
    amount: float
    amount_base: float
    currency: str
    timestamp: datetime
    status: TransactionStatus
    created_at: datetime | None = None


@dataclass
class User:
    id: str
    name: str
    email: str
    tier: Tier
    created_at: datetime | None = None


@dataclass
class IngestResult:
    id: str
    source: str
    total_records: int
    successful_records: int
    failed_records: int
    timestamp: datetime
    errors: str | None = None
    created_at: datetime | None = None
    duration: float | None = None


@dataclass
class DailySummary:
    date: str
    count: int
    total_amount: float


@dataclass
class TierSummary:
    tier: str
    count: int
    total: float


@dataclass
class UserSummary:
    user_id: str
    name: str
    total: float
