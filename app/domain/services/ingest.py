import datetime
import logging
import uuid
from pathlib import Path

from sqlalchemy.exc import IntegrityError as SQLAlchemyIntegrityError

from app.domain.entities.models import IngestResult
from app.domain.services.transform_service import TransformService

JSON_FORMAT = ".json"
CSV_FORMAT = ".csv"
CHUNK_SIZE = 1000


logger = logging.getLogger(__name__)


class IngestService:
    def __init__(self, repository, schema, reader, transform_service: TransformService = None):
        self.repository = repository
        self.schema = schema
        self.reader = reader
        self.transform_service = transform_service or TransformService()

    def ingest_from_file(self, file_path: Path) -> IngestResult:
        current_line = 1
        errors = []
        successful_records = 0
        total_records = 0

        start_time = datetime.datetime.now()
        for chunk in self.reader.iter_chunks(file_path, chunk_size=CHUNK_SIZE):
            valid_records = []

            for line_number, record in enumerate(chunk, start=current_line):
                total_records += 1
                try:
                    validated_record = self.schema.model_validate(record)

                    record_dict = validated_record.model_dump()
                    if "currency" in record_dict and "amount" in record_dict:
                        record_dict = self.transform_service.convert_transaction_amount(record_dict)

                    valid_records.append(record_dict)
                except Exception as e:
                    logger.error(f"Error processing record at line {line_number}: {record} - {e}")
                    errors.append(f"Line {line_number}: {str(e)}")

            if valid_records:
                try:
                    self.repository.bulk_insert(valid_records)
                    successful_records += len(valid_records)
                    logger.info(f"Successfully ingested {len(valid_records)} records from {file_path}")

                except SQLAlchemyIntegrityError as e:
                    error_msg = str(e.orig) if hasattr(e, "orig") else str(e)
                    logger.error(f"Database integrity error during bulk insert: {error_msg}")

                    if "foreign key constraint" in error_msg.lower():
                        logger.error(
                            "Foreign key constraint violation. Ensure dependent data "
                            "(e.g., users) is loaded before referencing data (e.g., transactions)."
                        )

                    errors.append(f"Lines {current_line}-{current_line + len(chunk) - 1}: {error_msg}")
                    self.repository.rollback()

                except Exception as e:
                    logger.error(f"Unexpected error during bulk insert: {e}")
                    errors.append(f"Lines {current_line}-{current_line + len(chunk) - 1}: {str(e)}")
                    self.repository.rollback()

            current_line += len(chunk)

        if errors:
            logger.warning(f"Ingestion completed with {len(errors)} errors. See logs for details.")

        end_time = datetime.datetime.now()
        duration = (end_time - start_time).total_seconds()
        logger.info(f"Ingestion completed in {duration} seconds.")

        try:
            self.repository.commit()
        except SQLAlchemyIntegrityError as e:
            error_msg = str(e.orig) if hasattr(e, "orig") else str(e)
            logger.error(f"Database integrity error during commit: {error_msg}")

            if "foreign key constraint" in error_msg.lower():
                logger.error(
                    "Foreign key constraint violation during commit. All records in this file have been rolled back."
                )

            errors.append(f"Commit failed: {error_msg}")
            successful_records = 0
            failed_records = total_records
            self.repository.rollback()
        except Exception as e:
            logger.error(f"Unexpected error during commit: {e}")
            errors.append(f"Commit failed: {str(e)}")
            successful_records = 0
            failed_records = total_records
            self.repository.rollback()
        else:
            failed_records = len(errors)

        errors_str = None
        if errors:
            errors_str = "; ".join(errors)

        result = IngestResult(
            id=str(uuid.uuid4()),
            source=file_path.name,
            total_records=total_records,
            successful_records=successful_records,
            failed_records=failed_records,
            timestamp=datetime.datetime.now(),
            errors=errors_str,
            duration=duration,
        )

        return result
