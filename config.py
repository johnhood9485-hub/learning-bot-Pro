import os
BOT_NAME = os.getenv("BOT_NAME", "Autoset")
DISCORD_TOKEN = os.environ["DISCORD_TOKEN"]
DATABASE_URL = os.environ["DATABASE_URL"]
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
GEMINI_KEYS = [k.strip() for k in os.environ["GEMINI_API_KEYS"].split(",") if k.strip()]
MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
HISTORY_KEEP = int(os.getenv("HISTORY_KEEP", "30"))
HISTORY_DAYS = int(os.getenv("HISTORY_DAYS", "30"))
DB_SOFT_LIMIT_MB = int(os.getenv("DB_SOFT_LIMIT_MB", "400"))