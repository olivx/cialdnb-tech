from pydantic_settings import BaseSettings, SettingsConfigDict


class BaseConfig(BaseSettings):
    model_config = SettingsConfigDict(
        extra="ignore",
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
    )


class AppConfig(BaseConfig):
    app_name: str = "cialdnb"
    debug: bool = False
    log_level: str = "INFO"


class IngestConfig(BaseConfig):
    input_dir: str


class MySqlConfig(BaseConfig):
    mysql_db: str
    mysql_host: str
    mysql_port: int
    mysql_user: str
    mysql_password: str
    db_pool_size: int
    db_max_overflow: int
    db_pool_timeout: int
    db_pool_recycle: int


class Config(BaseConfig):
    def __init__(self) -> None:
        sub_settings = {
            "mysql": MySqlConfig(),
            "app": AppConfig(),
            "ingest": IngestConfig(),
        }
        super().__init__(**sub_settings)

    mysql: MySqlConfig
    app: AppConfig
    ingest: IngestConfig
