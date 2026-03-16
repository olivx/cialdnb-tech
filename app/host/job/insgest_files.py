import logging
from pathlib import Path

from app.config import IngestConfig
from app.domain.entities.schema import IngestTransaction, IngestUser
from app.domain.repositories.ingest_repository import IngestResultRepository, TransactionRepository, UserRepository
from app.domain.repositories.session import MySqlConnection
from app.domain.services.ingest import IngestService
from app.domain.services.readers import DEFAULT_ENCODING, CSVReader, JSONReader

EXPECTED_TRANSACTION_FILE = "transactions.json"
EXPECTED_USER_FILE = "users.csv"
EXPECTED_FILES = [EXPECTED_TRANSACTION_FILE, EXPECTED_USER_FILE]

# Processing order matters due to foreign key constraints
# Users must be processed before transactions
FILE_PROCESSING_ORDER = {
    "users.csv": 1,
    "transactions.json": 2,
}

logger = logging.getLogger(__name__)


class IngestFilesJob:
    def __init__(self, db_session_factory: MySqlConnection, config: IngestConfig):
        self._db_session_factory = db_session_factory
        self._config = config
        self.repository = IngestResultRepository(db_session_factory)

    def validate_file(self, file_path: Path) -> bool:
        if file_path.name not in EXPECTED_FILES:
            logger.error(f"File {file_path} has an unsupported format. Supported formats are: {EXPECTED_FILES}")
            return False

        if not file_path.exists() or not file_path.is_file():
            logger.error(f"File {file_path} does not exist or is not a file.")
            return False

        try:
            with open(file_path, encoding=DEFAULT_ENCODING):
                pass
            logger.info(f"File {file_path} is valid and can be read.")
            return True
        except UnicodeDecodeError as e:
            logger.error(
                f"File {file_path} is likely corrupted or has incorrect encoding "
                f"({DEFAULT_ENCODING}). Decode error at byte {e.start}."
            )
            return False
        except OSError as e:
            logger.error(f"Error opening file {file_path}: {e}")
            return False

    def setup_service(self, file_path: Path) -> IngestService:
        dataset = file_path.stem.lower()
        extension = file_path.suffix.lower()

        readers = {
            ".csv": CSVReader(),
            ".json": JSONReader(),
        }

        datasets = {
            "users": (UserRepository(self._db_session_factory), IngestUser),
            "transactions": (TransactionRepository(self._db_session_factory), IngestTransaction),
        }

        if extension not in readers:
            raise ValueError(f"Unsupported file extension: {extension}")

        if dataset not in datasets:
            raise ValueError(f"Unknown dataset: {dataset}")

        reader = readers[extension]
        repository, schema = datasets[dataset]

        return IngestService(
            repository=repository,
            schema=schema,
            reader=reader,
        )

    def execute(self, input_dir: str | None = None):
        directory = Path(input_dir or self._config.input_dir)
        if not directory.exists() or not directory.is_dir():
            raise ValueError(f"Invalid input directory: {directory}")
        results = []
        valid_files = []
        for file_path in directory.iterdir():
            if not file_path.is_file():
                continue

            if not self.validate_file(file_path):
                continue

            valid_files.append(file_path)

        sorted_files = sorted(valid_files, key=lambda x: FILE_PROCESSING_ORDER.get(x.name, 999))
        logger.info(f"Processing files in order: {[f.name for f in sorted_files]}")

        for file_path in sorted_files:
            # Check if this file has already been ingested
            if self.repository.get_by_source(file_path.name):
                logger.info(f"File {file_path.name} has already been ingested. Skipping.")
                continue

            try:
                service = self.setup_service(file_path)
            except ValueError as e:
                logger.error(f"Error to setup ingest service: {file_path}: {e}")
                continue

            try:
                result = service.ingest_from_file(file_path)
                self.repository.add(result)
                results.append(result)
            except Exception as e:
                logger.error(f"Error ingesting file {file_path}: {e}")
                continue
        self.repository.commit()
        return results
