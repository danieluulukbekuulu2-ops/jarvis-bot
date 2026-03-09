import asyncio
import logging
import os
import uvicorn

from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from bot.config import TELEGRAM_BOT_TOKEN
from bot.handlers.chat import router as chat_router
from bot.handlers.tracker import router as tracker_router
from bot.handlers.habits_inline import router as inline_router
from bot.services.scheduler import setup_scheduler
from web.server import app as web_app

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


async def run_web():
    port = int(os.getenv("PORT", 8000))
    config = uvicorn.Config(web_app, host="0.0.0.0", port=port, log_level="warning")
    server = uvicorn.Server(config)
    await server.serve()


async def run_bot():
    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(inline_router)   # callbacks first
    dp.include_router(tracker_router)
    dp.include_router(chat_router)

    scheduler = setup_scheduler(bot)
    scheduler.start()
    log.info("Scheduler started (morning 07:00, evening 21:00)")

    log.info("Bot started (polling)...")
    await dp.start_polling(bot, drop_pending_updates=True)


async def main():
    await asyncio.gather(run_web(), run_bot())


if __name__ == "__main__":
    asyncio.run(main())
