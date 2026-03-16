from sqlalchemy import Engine

from app.domain.repositories.schema import metadata


def migrate_tables(engine: Engine) -> None:
    metadata.create_all(engine)


def drop_tables(engine: Engine) -> None:
    metadata.drop_all(engine)
