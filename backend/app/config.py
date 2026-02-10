from pathlib import Path
from typing import Any, Dict

import os
import yaml
from pydantic import BaseModel


ROOT_DIR = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT_DIR / "config.yaml"


class ForecastConfig(BaseModel):
    generation_hour_utc: int = 2  # 0-23, hour of day to run generator
    history_window_days: int = 7  # how many past days to average


class AppSettings(BaseModel):
    database_url: str
    forecast: ForecastConfig = ForecastConfig()


def _load_raw_config() -> Dict[str, Any]:
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


def get_settings() -> AppSettings:
    raw = _load_raw_config()
    db_url = os.getenv(
        "DATABASE_URL",
        raw.get("database_url", "postgresql://kfc:kfc@db:5433/kfc"),
    )
    forecast_raw = raw.get("forecast", {}) or {}
    forecast_cfg = ForecastConfig(
        generation_hour_utc=forecast_raw.get("generation_hour_utc", 2),
        history_window_days=forecast_raw.get("history_window_days", 7),
    )
    return AppSettings(database_url=db_url, forecast=forecast_cfg)


settings = get_settings()
