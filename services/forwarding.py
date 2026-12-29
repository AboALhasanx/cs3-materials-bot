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
    individual messages are forwardable. It also requires message IDs to be
    strictly increasing. For unordered catalogs, preserve their chosen order
    by forwarding messages individually instead of sorting them.
    """
    if not message_ids:
        return []
    if len(message_ids) == 1:
        return [bot.forward_message(destination, source, message_ids[0])]

    if any(left >= right for left, right in zip(message_ids, message_ids[1:])):
        logger.info(
            "Forwarding %d unordered content message(s) individually "
            "to preserve catalog order",
            len(message_ids),
        )
        return [
            bot.forward_message(destination, source, message_id)
            for message_id in message_ids
        ]

    forward_many = getattr(bot, "forward_messages", None)
    if not callable(forward_many):
        return [
            bot.forward_message(destination, source, message_id)
            for message_id in message_ids
        ]

    try:
        return forward_many(destination, source, message_ids)
    except Exception as batch_error:
        # A timeout can happen after Telegram accepted the batch; retrying
        # then could duplicate files. Fall back only on a definite API 400.
        if getattr(batch_error, "error_code", None) != 400:
            raise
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
