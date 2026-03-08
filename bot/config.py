import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OWNER_CHAT_ID = int(os.getenv("OWNER_CHAT_ID", "0"))
# On Railway: set this to your generated domain, e.g. https://assistant-bot.up.railway.app
WEB_URL = os.getenv("WEB_URL", "http://localhost:8000")
