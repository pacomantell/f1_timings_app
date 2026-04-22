from pydantic import ConfigDict
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openf1_base_url: str = "https://api.openf1.org/v1"
    ws_rate_limit_hz: float = 1.0        # WebSocket broadcast rate (Hz)
    openf1_poll_interval_s: float = 5.0  # OpenF1 REST polling interval (seconds)
    sqlite_db_path: str = "f1_timing.db"
    log_level: str = "INFO"

    model_config = ConfigDict(env_file=".env", extra="ignore")


settings = Settings()
