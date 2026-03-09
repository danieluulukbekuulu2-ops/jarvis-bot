import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from bot.config import TELEGRAM_BOT_TOKEN
from bot.handlers.chat import router as chat_router
from bot.handlers.tracker import router as tracker_router
from bot.handlers.habits_inline import router as inline_router
from bot.services.scheduler import setup_scheduler

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


async def main():
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(inline_router)
    dp.include_router(tracker_router)
    dp.include_router(chat_router)

    scheduler = setup_scheduler(bot)
    scheduler.start()
    log.info("Scheduler started")
    log.info("Jarvis started (polling)...")

    await dp.start_polling(bot, drop_pending_updates=True)


if __name__ == "__main__":
    asyncio.run(main())
