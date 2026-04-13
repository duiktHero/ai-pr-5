from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv


DEFAULT_FERNET_KEY = "0Q16cTUG6CKEM5Qn2ATqNnSboP8GrFVHdWu3UwXPY2k="


def _to_bool(raw_value: str | None, default: bool) -> bool:
    if raw_value is None:
        return default
    return raw_value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(slots=True)
class Settings:
    bot_token: str
    database_url: str
    openweather_api_key: str
    exchangerate_api_key: str
    payment_provider_token: str
    payment_currency: str
    web_secret_key: str
    encryption_key: str
    web_host: str
    web_port: int
    webapp_url: str
    shop_name: str
    default_city: str
    currency_base: str
    run_web_app: bool

    @property
    def local_web_url(self) -> str:
        return f"http://{self.web_host}:{self.web_port}"


def load_settings() -> Settings:
    load_dotenv()
    port_value = os.getenv("PORT", os.getenv("WEB_PORT", "5000"))
    return Settings(
        bot_token=os.getenv("BOT_TOKEN", ""),
        database_url=os.getenv("DATABASE_URL", "sqlite:///camera_select.db"),
        openweather_api_key=os.getenv("OPENWEATHER_API_KEY", ""),
        exchangerate_api_key=os.getenv("EXCHANGERATE_API_KEY", ""),
        payment_provider_token=os.getenv("PAYMENT_PROVIDER_TOKEN", ""),
        payment_currency=os.getenv("PAYMENT_CURRENCY", "UAH"),
        web_secret_key=os.getenv("WEB_SECRET_KEY", "change-me"),
        encryption_key=os.getenv("ENCRYPTION_KEY", DEFAULT_FERNET_KEY),
        web_host=os.getenv("WEB_HOST", "0.0.0.0"),
        web_port=int(port_value),
        webapp_url=os.getenv("WEBAPP_URL", ""),
        shop_name=os.getenv("SHOP_NAME", "CamSelect — Підбір відеокамер"),
        default_city=os.getenv("DEFAULT_CITY", "Kyiv"),
        currency_base=os.getenv("CURRENCY_BASE", "UAH"),
        run_web_app=_to_bool(os.getenv("RUN_WEB_APP"), True),
    )