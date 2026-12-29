from types import SimpleNamespace

from services.activity_log import ActivityLogger


class FakeBot:
    def __init__(self):
        self.sent = []
        self.forwarded = []

    def send_message(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text, kwargs))
        return SimpleNamespace(message_id=700)

    def forward_message(self, **kwargs):
        self.forwarded.append(kwargs)


def _message(*, user_id=42, content_type="text", text="hello"):
    return SimpleNamespace(
        from_user=SimpleNamespace(
            id=user_id,
            username="sample_user",
            first_name="Sam",
            last_name="User",
        ),
        chat=SimpleNamespace(id=42),
        message_id=99,
        content_type=content_type,
        text=text,
    )


def test_text_activity_is_logged_as_a_reply():
    bot = FakeBot()
    logger = ActivityLogger(bot, admin_id=1, log_channel_id=-100)

    logger.log_and_forward(_message(text="button press"))

    assert len(bot.sent) == 2
    assert bot.sent[0][0] == -100
    assert "sample_user" in bot.sent[0][1]
    assert bot.sent[1][1] == "button press"
    assert bot.sent[1][2] == {"reply_to_message_id": 700}
    assert bot.forwarded == []


def test_non_text_activity_is_forwarded_to_log_channel():
    bot = FakeBot()
    logger = ActivityLogger(bot, admin_id=1, log_channel_id=-100)

    logger.log_and_forward(_message(content_type="document", text=None))

    assert len(bot.sent) == 1
    assert bot.forwarded == [
        {"chat_id": -100, "from_chat_id": 42, "message_id": 99}
    ]


def test_admin_activity_is_not_logged():
    bot = FakeBot()
    logger = ActivityLogger(bot, admin_id=42, log_channel_id=-100)

    logger.log_and_forward(_message(user_id=42))

    assert bot.sent == []
    assert bot.forwarded == []


def test_logging_failure_does_not_raise_to_handler():
    class BrokenBot(FakeBot):
        def send_message(self, chat_id, text, **kwargs):
            raise RuntimeError("log channel unavailable")

    logger = ActivityLogger(BrokenBot(), admin_id=1, log_channel_id=-100)

    logger.log_and_forward(_message())
