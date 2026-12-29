"""Handlers for content-catalog buttons."""

from __future__ import annotations

import logging

from services.forwarding import forward_content_messages

logger = logging.getLogger(__name__)

_UNAVAILABLE = "⏳ماكو حاليا هذا الملف"
_FORWARD_ERROR = "💢اكو مشكلة من البوت.\n حاول مرة ثانية"


def deliver_content(bot, message, command, registry, channel_ids) -> bool:
    """Deliver the catalog entry for a command; return whether it succeeded."""
    content = registry.get_content_for_command(command)
    if content is None:
        bot.reply_to(message, _UNAVAILABLE)
        return False

    channel_id = channel_ids.get(content.get("channel_key"))
    message_ids = content.get("message_ids") or []
    if channel_id is None or not message_ids:
        bot.reply_to(message, _UNAVAILABLE)
        return False

    try:
        forward_content_messages(
            bot,
            message.chat.id,
            channel_id,
            message_ids,
        )
    except Exception as exc:
        logger.error(
            "Content forwarding failed (type=%s, code=%s, description=%s)",
            type(exc).__name__,
            getattr(exc, "error_code", None),
            str(getattr(exc, "description", ""))[:240],
        )
        bot.reply_to(message, _FORWARD_ERROR)
        return False

    bot.reply_to(message, "⬆️⬆️🫡")
    return True


def register_content_handlers(bot, registry, channel_ids, activity_logger):
    """Register the catch-all content button handler after menu handlers."""

    @bot.message_handler(
        func=lambda message: registry.get_command_for_button(message.text)
        is not None
    )
    def handle_content_button(message):
        activity_logger(message)
        command = registry.get_command_for_button(message.text)
        deliver_content(bot, message, command, registry, channel_ids)

    return handle_content_button
