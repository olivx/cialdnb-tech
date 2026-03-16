import csv
import json
from abc import ABC, abstractmethod
from collections.abc import Iterator
from pathlib import Path

DEFAULT_ENCODING = "utf-8"


class IngestFileReader(ABC):
    @abstractmethod
    def iter_chunks(self, path: Path, chunk_size: int) -> Iterator[list[dict]]:
        raise NotImplementedError("Subclasses must implement the reader method")

    def reader_chunks(self, iterable, size: int) -> Iterator[list[dict]]:
        if size <= 0:
            raise ValueError("size must be greater than 0")

        batch = []
        for item in iterable:
            batch.append(dict(item))
            if len(batch) == size:
                yield batch
                batch = []

        if batch:
            yield batch


class CSVReader(IngestFileReader):
    def iter_chunks(self, path: Path, chunk_size: int) -> Iterator[list[dict]]:
        with path.open("r", encoding=DEFAULT_ENCODING, newline="") as file:
            data = csv.DictReader(file)
            yield from self.reader_chunks(data, chunk_size)


class JSONReader(IngestFileReader):
    def iter_chunks(self, path: Path, chunk_size: int) -> Iterator[list[dict]]:
        with path.open("r", encoding=DEFAULT_ENCODING) as file:
            data = json.load(file)

        if not isinstance(data, list):
            raise ValueError(f"Expected a JSON array in file {path.name}")

        yield from self.reader_chunks(data, chunk_size)
