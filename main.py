"""Головний файл запуску Discord-бота."""

import asyncio
import logging
from pathlib import Path

import discord
from discord.ext import commands

from database.db_handler import DatabaseHandler
from utils.config import Config

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)

COGS_DIR = Path(__file__).parent / "cogs"


class IlumusBot(commands.Bot):
    """Головний клас бота з підтримкою slash-команд."""

    def __init__(self) -> None:
        intents = discord.Intents.default()
        intents.message_content = True
        intents.members = True

        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
        )
        self.db = DatabaseHandler(Config.get_db_path())

    async def setup_hook(self) -> None:
        """Викликається перед підключенням до Discord."""
        await self.db.connect()
        logger.info("База даних підключена: %s", self.db.db_path)
        await self.load_all_cogs()
        await self.tree.sync()
        logger.info("Slash-команди синхронізовано з Discord")

    async def close(self) -> None:
        """Закриває з'єднання з БД перед завершенням роботи."""
        await self.db.close()
        await super().close()

    async def load_all_cogs(self) -> None:
        """Автоматично завантажує всі Python-модулі з папки cogs/."""
        for cog_file in sorted(COGS_DIR.glob("*.py")):
            if cog_file.stem.startswith("_"):
                continue

            extension = f"cogs.{cog_file.stem}"
            try:
                await self.load_extension(extension)
                logger.info("Модуль завантажено: %s", extension)
            except Exception:
                logger.exception("Не вдалося завантажити модуль: %s", extension)


async def main() -> None:
    Config.validate()
    bot = IlumusBot()

    @bot.event
    async def on_ready() -> None:
        assert bot.user is not None
        logger.info("Бот %s успішно запущено (ID: %s)", bot.user.name, bot.user.id)
        logger.info("Підключено до %d сервер(ів)", len(bot.guilds))

    async with bot:
        await bot.start(Config.DISCORD_TOKEN)


if __name__ == "__main__":
    asyncio.run(main())
