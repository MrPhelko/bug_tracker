import json
import os
import logging
from datetime import datetime

import gspread
import httpx
from google.oauth2.service_account import Credentials
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "credentials.json")
HASHTAG = os.getenv("HASHTAG", "#feedback")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "google/gemini-2.0-flash-001")

CLASSIFY_PROMPT = """You are a QA bug classifier. Given a bug report, respond with ONLY a JSON object (no markdown, no extra text):
{"severity": "<low|mid|high>", "type": "<ui|logic|back>"}

Severity guide:
- low: cosmetic issues, typos, minor visual glitches
- mid: functional issues that have workarounds
- high: critical bugs, crashes, data loss, security issues

Type guide:
- ui: visual, layout, styling, text display issues
- logic: incorrect behavior, wrong calculations, broken flows
- back: server errors, API failures, database issues, performance

Bug report:
"""

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


def get_sheet():
    creds = Credentials.from_service_account_file(GOOGLE_CREDENTIALS_FILE, scopes=SCOPES)
    client = gspread.authorize(creds)
    spreadsheet = client.open_by_key(GOOGLE_SHEET_ID)
    sheet = spreadsheet.sheet1
    return sheet


async def classify_bug(text: str) -> tuple[str, str]:
    """Call OpenRouter to classify bug severity and type."""
    if not OPENROUTER_API_KEY:
        return "unknown", "unknown"

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": OPENROUTER_MODEL,
                    "messages": [
                        {"role": "user", "content": CLASSIFY_PROMPT + text}
                    ],
                    "max_tokens": 50,
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"].strip()
            result = json.loads(content)

            severity = result.get("severity", "unknown")
            bug_type = result.get("type", "unknown")

            valid_severities = {"low", "mid", "high"}
            valid_types = {"ui", "logic", "back"}
            severity = severity if severity in valid_severities else "unknown"
            bug_type = bug_type if bug_type in valid_types else "unknown"

            return severity, bug_type
    except Exception:
        logger.exception("OpenRouter classification failed")
        return "unknown", "unknown"


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    message = update.effective_message
    if not message or not message.text:
        return

    text = message.text
    if HASHTAG.lower() not in text.lower():
        return

    user = message.from_user
    name = user.full_name if user else "Unknown"
    username = f"@{user.username}" if user and user.username else ""

    # Remove the hashtag from the message text for cleaner storage
    clean_text = text.replace(HASHTAG, "").strip()

    # Use the actual message timestamp from Telegram (UTC)
    msg_time = message.date.strftime("%Y-%m-%d %H:%M:%S")

    # Classify bug via OpenRouter
    severity, bug_type = await classify_bug(clean_text)

    try:
        sheet = get_sheet()
        sheet.append_row([msg_time, name, username, HASHTAG, severity, bug_type, clean_text])
        await message.reply_text(
            f"✅ Записано!\n🔸 Severity: {severity}\n🔸 Type: {bug_type}"
        )
        logger.info("Saved message from %s [%s/%s]: %s", name, severity, bug_type, clean_text[:50])
    except Exception:
        logger.exception("Failed to write to Google Sheets")
        await message.reply_text("❌ Ошибка записи. Попробуйте позже.")


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set")
    if not GOOGLE_SHEET_ID:
        raise SystemExit("GOOGLE_SHEET_ID is not set")

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    logger.info("Bot started, listening for '%s' messages...", HASHTAG)
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
