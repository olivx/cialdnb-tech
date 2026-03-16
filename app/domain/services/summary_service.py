from datetime import datetime

from app.domain.entities.schema import IngestSummary
from app.domain.repositories.ingest_repository import TransactionRepository, UserRepository


class SummaryService:
    def __init__(self, transaction_repository: TransactionRepository, user_repository: UserRepository):
        self.user_repository = user_repository
        self.transaction_repository = transaction_repository

    def get_daily_summary(self, timestamp: datetime) -> IngestSummary:
        daily_summary = self.transaction_repository.get_daily_summary(timestamp)
        tier_summary = self.user_repository.get_tier_summary(timestamp)
        top_users = self.user_repository.get_top_users(timestamp)

        return IngestSummary(
            daily_summary=[daily_summary] if daily_summary else [],
            tier_summary=tier_summary if tier_summary else [],
            top_users=top_users if top_users else [],
        )
