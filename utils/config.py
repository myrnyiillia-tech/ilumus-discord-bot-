"""Завантаження конфігурації з .env та глобальні константи."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Шлях до кореня проєкту (на рівень вище за utils/)
BASE_DIR = Path(__file__).resolve().parent.parent

# Завантажуємо змінні середовища з .env у корені проєкту
load_dotenv(BASE_DIR / ".env")


class Config:
    """Централізоване сховище налаштувань бота."""

    DISCORD_TOKEN: str = os.getenv("DISCORD_TOKEN", "")
    DB_URL: str = os.getenv("DB_URL", "sqlite:///data/bot.db")

    @classmethod
    def get_db_path(cls) -> Path:
        """Повертає шлях до файлу SQLite з DB_URL."""
        if cls.DB_URL.startswith("sqlite:///"):
            relative_path = cls.DB_URL.removeprefix("sqlite:///")
            return BASE_DIR / relative_path
        raise ValueError(
            f"Непідтримуваний DB_URL: {cls.DB_URL}. "
            "Наразі підтримується лише SQLite (sqlite:///...)."
        )

    @classmethod
    def validate(cls) -> None:
        """Перевіряє наявність обов'язкових змінних перед запуском."""
        if not cls.DISCORD_TOKEN or cls.DISCORD_TOKEN == "your_bot_token_here":
            raise ValueError(
                "DISCORD_TOKEN не задано. "
                "Вкажіть токен бота у файлі .env"
            )
