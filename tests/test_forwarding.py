import pytest

from services.forwarding import forward_content_messages


class BatchUnsupportedBot:
    def __init__(self):
        self.individual_ids = []

    def forward_messages(self, destination, source, message_ids):
        error = RuntimeError("bulk endpoint rejected")
        error.error_code = 400
        error.description = "Bad Request"
        raise error

    def forward_message(self, destination, source, message_id):
        self.individual_ids.append(message_id)
        return message_id


def test_bulk_forward_failure_falls_back_in_original_order(caplog):
    bot = BatchUnsupportedBot()
    caplog.set_level("WARNING")

    result = forward_content_messages(bot, 100, -200, [2, 4, 8])

    assert result == [2, 4, 8]
    assert bot.individual_ids == [2, 4, 8]
    assert "retrying 3 message(s) individually" in caplog.text


def test_single_message_uses_single_forward_without_bulk_call():
    bot = BatchUnsupportedBot()

    result = forward_content_messages(bot, 100, -200, [7])

    assert result == [7]
    assert bot.individual_ids == [7]


def test_unordered_catalog_ids_skip_bulk_and_preserve_order(caplog):
    class Bot:
        def __init__(self):
            self.individual_ids = []

        def forward_messages(self, destination, source, message_ids):
            raise AssertionError("bulk forward must not receive unordered IDs")

        def forward_message(self, destination, source, message_id):
            self.individual_ids.append(message_id)
            return message_id

    bot = Bot()
    ids = [234, 235, 240, 226, 264, 267]
    caplog.set_level("INFO")

    result = forward_content_messages(bot, 100, -200, ids)

    assert result == ids
    assert bot.individual_ids == ids
    assert "preserve catalog order" in caplog.text


def test_fallback_error_is_not_hidden():
    class BrokenBot(BatchUnsupportedBot):
        def forward_message(self, destination, source, message_id):
            raise ValueError("source message unavailable")

    with pytest.raises(ValueError, match="source message unavailable"):
        forward_content_messages(BrokenBot(), 100, -200, [1, 2])


def test_transport_error_does_not_retry_and_risk_duplicate_delivery():
    class TimedOutBot(BatchUnsupportedBot):
        def forward_messages(self, destination, source, message_ids):
            raise TimeoutError("request timed out after send")

    bot = TimedOutBot()
    with pytest.raises(TimeoutError, match="after send"):
        forward_content_messages(bot, 100, -200, [1, 2])
    assert bot.individual_ids == []
