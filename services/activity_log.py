"""Telegram channel activity logging."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


class ActivityLogger:
    """Mirror user activity to the configured Telegram log channel."""

    def __init__(self, bot, admin_id: int, log_channel_id: int):
        self.bot = bot
        self.admin_id = admin_id
        self.log_channel_id = log_channel_id

    def log_and_forward(self, message) -> None:
        try:
            user = message.from_user
            user_id = user.id
            if user_id == self.admin_id:
                return

            username = f"@{user.username}" if user.username else "NoUsername"
            first_name = user.first_name or ""
            last_name = user.last_name or ""
            full_name = f"{first_name} {last_name}".strip()
            log_message = (
                "👤 رسالة جديدة:\n"
                f"• الاسم: {full_name}\n"
                f"• اليوزر: {username}\n"
                f"• الايدي: {user_id}\n"
                f"• نوع الرسالة: {message.content_type}\n"
                "• من البوت @cs_stg3_bot\n"
            )

            sent = self.bot.send_message(self.log_channel_id, log_message)
            if message.content_type == "text":
                self.bot.send_message(
                    self.log_channel_id,
                    message.text,
                    reply_to_message_id=sent.message_id,
                )
            else:
                try:
                    self.bot.forward_message(
                        chat_id=self.log_channel_id,
                        from_chat_id=message.chat.id,
                        message_id=message.message_id,
                    )
                except Exception as exc:
                    logger.warning(
                        "Activity message forwarding failed (%s)",
                        type(exc).__name__,
                    )
        except Exception as exc:
            # Activity logging must not prevent the bot from serving the user.
            logger.warning("Activity logging failed (%s)", type(exc).__name__)
