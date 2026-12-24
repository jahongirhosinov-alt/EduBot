from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from config import load_settings
from database import Database
from handlers import router


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        stream=sys.stdout,
    )


async def set_bot_commands(bot: Bot) -> None:
    commands = [
        BotCommand(command="start", description="Botni ishga tushirish"),
        BotCommand(command="menu", description="Kurslar menyusi"),
        BotCommand(command="help", description="Yordam"),
    ]
    await bot.set_my_commands(commands)


async def main() -> None:
    setup_logging()
    logger = logging.getLogger(__name__)

    try:
        settings = load_settings(require_token=True)
    except ValueError as exc:
        logger.error("Konfiguratsiya xatosi: %s", exc)
        sys.exit(1)

    db = Database(settings.db_path)
    await db.init()
    logger.info("SQLite ma'lumotlar bazasi tayyor: %s", settings.db_path)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp["settings"] = settings
    dp["db"] = db
    dp.include_router(router)

    try:
        await set_bot_commands(bot)
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("EduBot polling rejimida ishga tushdi...")
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        logger.info("Bot sessiyasi yopildi.")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Bot to‘xtatildi.")
    except SystemExit:
        raise
