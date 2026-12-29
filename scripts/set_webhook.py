"""Register the deployed CS3 webhook without displaying secret values."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from urllib.parse import urlparse

import telebot

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import BOT_TOKEN, TELEGRAM_WEBHOOK_SECRET


def main() -> None:
    url = os.getenv(
        "WEBHOOK_URL",
        "https://cs-stg3-bot.vercel.app/webhook",
    ).strip()
    parsed = urlparse(url)
    if parsed.scheme != "https" or not parsed.netloc or parsed.path != "/webhook":
        raise SystemExit("WEBHOOK_URL must be an HTTPS URL ending in /webhook")
    if not TELEGRAM_WEBHOOK_SECRET or len(TELEGRAM_WEBHOOK_SECRET) > 256:
        raise SystemExit("TELEGRAM_WEBHOOK_SECRET is missing or invalid")
    if not all(
        (char.isascii() and char.isalnum()) or char in "_-"
        for char in TELEGRAM_WEBHOOK_SECRET
    ):
        raise SystemExit("TELEGRAM_WEBHOOK_SECRET contains unsupported characters")

    bot = telebot.TeleBot(BOT_TOKEN, threaded=False)
    if not bot.set_webhook(
        url=url,
        secret_token=TELEGRAM_WEBHOOK_SECRET,
        max_connections=8,
        drop_pending_updates=False,
    ):
        raise SystemExit("Telegram setWebhook returned false")

    info = bot.get_webhook_info()
    print("Webhook set:", info.url == url)
    print("Webhook host:", urlparse(info.url).netloc if info.url else "(none)")
    print("Pending updates preserved:", info.pending_update_count)
    print("Telegram delivery error present:", bool(info.last_error_message))


if __name__ == "__main__":
    main()
