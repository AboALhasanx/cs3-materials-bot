from types import SimpleNamespace

from handlers.navigation import register_navigation_handlers


class FakeBot:
    def __init__(self):
        self.handlers = []
        self.replies = []
        self.messages = []

    def message_handler(self, **filters):
        def register(callback):
            self.handlers.append((filters, callback))
            return callback

        return register

    def reply_to(self, message, text, **kwargs):
        self.replies.append((message, text, kwargs))

    def send_message(self, chat_id, text, **kwargs):
        self.messages.append((chat_id, text, kwargs))

    def find_command(self, command):
        return next(
            callback
            for filters, callback in self.handlers
            if filters.get("commands") == [command]
        )

    def find_text(self, text):
        message = SimpleNamespace(text=text)
        return next(
            callback
            for filters, callback in self.handlers
            if filters.get("func") and filters["func"](message)
        )


def _setup():
    bot = FakeBot()
    activity = []
    gate_calls = []

    def activity_logger(message):
        activity.append(message.text)

    def check_and_respond(message, callback, *args):
        gate_calls.append(message.text)
        callback(message, *args)

    register_navigation_handlers(bot, activity_logger, check_and_respond)
    return bot, activity, gate_calls


def test_start_handler_logs_checks_membership_and_shows_main_keyboard():
    bot, activity, gate_calls = _setup()
    message = SimpleNamespace(text="/start", chat=SimpleNamespace(id=123))

    bot.find_command("start")(message)

    assert activity == ["/start"]
    assert gate_calls == ["/start"]
    assert len(bot.replies) == 1
    reply = bot.replies[0]
    assert reply[1].startswith("<b>• شلونهم ابطالنا")
    assert reply[2]["parse_mode"] == "HTML"
    assert reply[2]["reply_markup"] is not None


def test_course_one_route_returns_first_term_keyboard():
    bot, activity, gate_calls = _setup()
    message = SimpleNamespace(text="الكورس الاول", chat=SimpleNamespace(id=123))

    bot.find_text("الكورس الاول")(message)

    assert activity == ["الكورس الاول"]
    assert gate_calls == ["الكورس الاول"]
    markup = bot.replies[0][2]["reply_markup"]
    labels = {
        button["text"]
        for row in markup.keyboard
        for button in row
    }
    assert "القائمة الرئيسية" in labels


def test_return_to_main_menu_keeps_original_reply_text():
    bot, activity, gate_calls = _setup()
    message = SimpleNamespace(
        text="القائمة الرئيسية",
        chat=SimpleNamespace(id=123),
    )

    bot.find_text("القائمة الرئيسية")(message)

    assert activity == ["القائمة الرئيسية"]
    assert gate_calls == ["القائمة الرئيسية"]
    assert bot.replies[0][1] == "القائمة الرئيسية"
