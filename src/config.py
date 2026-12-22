from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Pipeline configuration loaded from environment variables or .env."""

    storage_backend: str = "local"  # "local" or "azure"
    local_data_dir: Path = Path("./data")
    azure_storage_account_url: str = ""
    azure_storage_connection_string: str = ""
    sql_connection_string: str = "sqlite:///./data/gold/analytics.db"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


def get_settings() -> Settings:
    return Settings()
