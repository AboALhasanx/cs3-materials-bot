import pytest

from services.forwarding import forward_content_messages


class BatchUnsupportedBot:
    def __init__(self):
        self.individual_ids = []

    def forward_messages(self, destination, source, message_ids):
        raise RuntimeError("bulk endpoint rejected")

    def forward_message(self, destination, source, message_id):
        self.individual_ids.append(message_id)
        return message_id


def test_bulk_forward_failure_falls_back_in_original_order(caplog):
    bot = BatchUnsupportedBot()

    result = forward_content_messages(bot, 100, -200, [4, 2, 8])

    assert result == [4, 2, 8]
    assert bot.individual_ids == [4, 2, 8]
    assert "retrying 3 message(s) individually" in caplog.text


def test_single_message_uses_single_forward_without_bulk_call():
    bot = BatchUnsupportedBot()

    result = forward_content_messages(bot, 100, -200, [7])

    assert result == [7]
    assert bot.individual_ids == [7]


def test_fallback_error_is_not_hidden():
    class BrokenBot(BatchUnsupportedBot):
        def forward_message(self, destination, source, message_id):
            raise ValueError("source message unavailable")

    with pytest.raises(ValueError, match="source message unavailable"):
        forward_content_messages(BrokenBot(), 100, -200, [1, 2])
