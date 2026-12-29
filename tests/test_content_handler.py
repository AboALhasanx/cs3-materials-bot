from types import SimpleNamespace

from handlers.content import deliver_content


class FakeRegistry:
    def __init__(self, content):
        self.content = content

    def get_content_for_command(self, command):
        return self.content if command == "sample" else None


class FakeBot:
    def __init__(self):
        self.forward_calls = []
        self.replies = []
        self.forward_error = None

    def forward_messages(self, destination, source, message_ids):
        self.forward_calls.append(("many", destination, source, message_ids))
        if self.forward_error:
            raise self.forward_error
        return message_ids

    def forward_message(self, destination, source, message_id):
        self.forward_calls.append(("one", destination, source, message_id))
        if self.forward_error:
            raise self.forward_error
        return message_id

    def reply_to(self, message, text):
        self.replies.append(text)


def _message():
    return SimpleNamespace(chat=SimpleNamespace(id=123))


def test_delivers_content_to_configured_channel_and_confirms():
    bot = FakeBot()
    registry = FakeRegistry(
        {
            "channel_key": "onefile",
            "message_ids": [10, 11],
        }
    )

    success = deliver_content(
        bot,
        _message(),
        "sample",
        registry,
        {"onefile": -1001},
    )

    assert success
    assert bot.forward_calls == [("many", 123, -1001, [10, 11])]
    assert bot.replies == ["⬆️⬆️🫡"]


def test_unknown_command_returns_unavailable_without_forwarding():
    bot = FakeBot()

    success = deliver_content(
        bot,
        _message(),
        "missing",
        FakeRegistry(None),
        {"onefile": -1001},
    )

    assert not success
    assert bot.forward_calls == []
    assert bot.replies == ["⏳ماكو حاليا هذا الملف"]


def test_missing_channel_mapping_returns_unavailable():
    bot = FakeBot()
    registry = FakeRegistry({"channel_key": "missing", "message_ids": [10]})

    success = deliver_content(bot, _message(), "sample", registry, {})

    assert not success
    assert bot.forward_calls == []
    assert bot.replies == ["⏳ماكو حاليا هذا الملف"]


def test_empty_message_ids_returns_unavailable():
    bot = FakeBot()
    registry = FakeRegistry({"channel_key": "onefile", "message_ids": []})

    success = deliver_content(
        bot,
        _message(),
        "sample",
        registry,
        {"onefile": -1001},
    )

    assert not success
    assert bot.forward_calls == []
    assert bot.replies == ["⏳ماكو حاليا هذا الملف"]


def test_forward_error_returns_user_facing_error():
    bot = FakeBot()
    bot.forward_error = RuntimeError("Telegram unavailable")
    registry = FakeRegistry({"channel_key": "onefile", "message_ids": [10]})

    success = deliver_content(
        bot,
        _message(),
        "sample",
        registry,
        {"onefile": -1001},
    )

    assert not success
    assert bot.replies == ["💢اكو مشكلة من البوت.\n حاول مرة ثانية"]
