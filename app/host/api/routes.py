import logging
from datetime import datetime

from fastapi import APIRouter, Request

from app.config import Config
from app.domain.entities.schema import IngestResult as IngestResultSchema
from app.domain.repositories.ingest_repository import TransactionRepository, UserRepository
from app.domain.services.summary_service import SummaryService
from app.host.api.errors import BadRequestError, NotFoundError
from app.host.api.schema import SummarySchema, TransactionSchema, UserStatsSchema
from app.host.job.insgest_files import IngestFilesJob

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", tags=["health"])
async def health_check():
    return {"status": "ok"}


@router.post("/ingest", tags=["ingest"], response_model=list[IngestResultSchema])
async def trigger_ingest(request: Request):
    db_session_factory = request.app.state.db_session_factory
    config = Config()

    logger.info(f"Ingest triggered. INPUT_DIR: {config.ingest.input_dir}")
    job = IngestFilesJob(db_session_factory, config.ingest)

    try:
        results = job.execute()
        logger.info(f"Ingest completed. Processed {len(results)} files.")
    except ValueError as e:
        logger.error(f"Ingest failed: {e}")
        raise BadRequestError(detail={"error": str(e)})

    return [
        IngestResultSchema(
            source=result.source,
            total_records=result.total_records,
            successful_records=result.successful_records,
            failed_records=result.failed_records,
            timestamp=result.timestamp,
            errors=result.errors,
            duration=result.duration,
        )
        for result in results
    ]


@router.get("/summary", tags=["summary"], response_model=SummarySchema)
async def get_summary(request: Request, date: str = None):
    expected_format = "%Y-%m-%d"
    try:
        timestamp = datetime.strptime(date, expected_format) if date else datetime.now()
    except Exception:
        raise BadRequestError(detail={"error": "Invalid date format. Expected format: YYYY-MM-DD"})

    db_session_factory = request.app.state.db_session_factory
    service = SummaryService(
        transaction_repository=TransactionRepository(db_session_factory),
        user_repository=UserRepository(db_session_factory),
    )

    summary = service.get_daily_summary(timestamp)
    return SummarySchema.from_entity(summary)


@router.get("/transactions", tags=["transactions"])
async def list_transactions(request: Request):
    db_session_factory = request.app.state.db_session_factory
    transaction_repository = TransactionRepository(db_session_factory)
    try:
        transactions = transaction_repository.list_transactions()
        return {"transactions": transactions}
    except ValueError as exc:
        raise BadRequestError(detail={"error": str(exc)}) from exc


@router.get("/transactions/{transaction_id}", tags=["transactions"], response_model=TransactionSchema)
async def get_transaction(request: Request, transaction_id: str):
    db_session_factory = request.app.state.db_session_factory
    transaction_repository = TransactionRepository(db_session_factory)
    transaction = transaction_repository.get(transaction_id)
    if not transaction:
        raise NotFoundError(detail={"error": "Transaction not found"})

    return TransactionSchema.from_entity(transaction)


@router.get("/users/{user_id}/stats", tags=["users"])
async def get_user_stats(request: Request, user_id: str):
    db_session_factory = request.app.state.db_session_factory
    user_repository = UserRepository(db_session_factory)
    stats = user_repository.get_user_stats(user_id)

    if not stats:
        raise NotFoundError(detail={"error": "User not found"})

    return UserStatsSchema(
        user_id=stats.user_id,
        name=stats.name,
        email=stats.email,
        tier=stats.tier,
        transaction_count=stats.transaction_count,
        total_amount=stats.total_amount,
        average_amount=stats.average_amount,
        last_transaction_at=stats.last_transaction_at,
    )
