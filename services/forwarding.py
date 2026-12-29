"""Telegram message forwarding with a compatibility fallback."""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)


def _api_error_details(error: Exception) -> tuple[object, str]:
    code = getattr(error, "error_code", None)
    description = getattr(error, "description", "")
    if not description:
        description = str(error)
    return code, description[:240]


def forward_content_messages(bot, destination, source, message_ids):
    """Forward one or more content messages, falling back to single forwards.

    Telegram's bulk-forward endpoint can reject a batch even when its
    individual messages are forwardable. Retry each message in the stored
    order before reporting a failure to the caller.
    """
    if not message_ids:
        return []
    if len(message_ids) == 1:
        return [bot.forward_message(destination, source, message_ids[0])]

    forward_many = getattr(bot, "forward_messages", None)
    if not callable(forward_many):
        return [
            bot.forward_message(destination, source, message_id)
            for message_id in message_ids
        ]

    try:
        return forward_many(destination, source, message_ids)
    except Exception as batch_error:
        code, description = _api_error_details(batch_error)
        logger.warning(
            "Telegram bulk forward failed (code=%s, description=%s); "
            "retrying %d message(s) individually",
            code,
            description,
            len(message_ids),
        )

    try:
        return [
            bot.forward_message(destination, source, message_id)
            for message_id in message_ids
        ]
    except Exception as fallback_error:
        code, description = _api_error_details(fallback_error)
        logger.error(
            "Telegram individual forward failed (code=%s, description=%s)",
            code,
            description,
        )
        raise
