"""CS3 bot bootstrap and local polling entrypoint."""

import time

import requests
import telebot
from requests.adapters import HTTPAdapter
from telebot import apihelper
from urllib3.util.retry import Retry

from config import (
    ADMIN_ID,
    BOT_TOKEN,
    LOG_CHANNEL_ID,
    TELEGRAM_PROXY_URL,
    cs_apps,
    cs_stg3,
    cs_stg3_deleted,
    cs_stg3_onefile,
)
from handlers.content import register_content_handlers
from handlers.navigation import register_navigation_handlers
from services.activity_log import ActivityLogger
from services.content_registry import ContentRegistry
from services.membership import MembershipChecker


def _configure_telegram_http() -> None:
    """Configure a pooled HTTP session for Telegram Bot API calls."""
    session = requests.Session()
    adapter = HTTPAdapter(
        pool_connections=20,
        pool_maxsize=20,
        max_retries=Retry(
            total=3,
            backoff_factor=0.2,
            status_forcelist=(500, 502, 503, 504),
            raise_on_status=False,
        ),
    )
    session.mount("https://", adapter)
    session.mount("http://", adapter)

    apihelper.session = session
    apihelper.SESSION_TIME_TO_LIVE = None
    apihelper.CONNECT_TIMEOUT = 5
    apihelper.READ_TIMEOUT = 10
    apihelper.LONG_POLLING_TIMEOUT = 10
    apihelper.proxy = (
        {"https": TELEGRAM_PROXY_URL}
        if TELEGRAM_PROXY_URL
        else None
    )


_configure_telegram_http()

bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None, threaded=False)
content_registry = ContentRegistry()
membership_checker = MembershipChecker(
    bot,
    cache_ttl=60,
    max_cache_size=4096,
)
activity_logger = ActivityLogger(bot, ADMIN_ID, LOG_CHANNEL_ID)

CHANNEL_IDS = {
    "cs_stg3": cs_stg3,
    "cs_stg3_onefile": cs_stg3_onefile,
    "cs_stg3_deleted": cs_stg3_deleted,
    "cs_apps": cs_apps,
}


def is_user_member(user_id, chat_id):
    return membership_checker.is_member(user_id, chat_id)


def check_and_respond(message, response_function, *args):
    """Check required channel membership before running a menu response."""
    user = message.from_user
    required_channels = ("@cs_stg3",)

    if all(is_user_member(user.id, channel) for channel in required_channels):
        response_function(message, *args)
        return

    bot.send_message(
        message.chat.id,
        f"⤦ اوكف {user.first_name} شو ما مشترك بالقناة ⁉️🫣\n"
        "اشترك وارجع اضغط على /start\n"
        "• قناة الملازم: @cs_stg3",
    )


# Register menu handlers first; the content handler is intentionally last.
register_navigation_handlers(
    bot,
    activity_logger.log_and_forward,
    check_and_respond,
)
register_content_handlers(
    bot,
    content_registry,
    CHANNEL_IDS,
    activity_logger.log_and_forward,
)


def run_polling() -> None:
    """Run the local long-polling mode; production uses app.py webhooks."""
    print("CS3 Bot is starting...")
    while True:
        try:
            if hasattr(bot, "_TeleBot__stop_polling"):
                bot._TeleBot__stop_polling.clear()
            bot.infinity_polling(
                timeout=10,
                long_polling_timeout=10,
                logger_level=None,
            )
        except KeyboardInterrupt:
            print("\nCS3 Bot stopped by user.")
            break
        except Exception as exc:
            print(f"Connection/Polling error: {type(exc).__name__}. Retrying.")
            time.sleep(2)


if __name__ == "__main__":
    run_polling()
