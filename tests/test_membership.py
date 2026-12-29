from types import SimpleNamespace

from services.membership import MembershipChecker


class FakeTelegram:
    def __init__(self):
        self.calls = []
        self.error = None
        self.status = "member"

    def get_chat_member(self, channel, user_id):
        self.calls.append((channel, user_id))
        if self.error is not None:
            raise self.error
        return SimpleNamespace(status=self.status)


def test_positive_membership_is_cached_for_short_ttl():
    now = [10.0]
    bot = FakeTelegram()
    checker = MembershipChecker(bot, cache_ttl=30, clock=lambda: now[0])

    assert checker.is_member(7, "@cs_stg3")
    assert checker.is_member(7, "@cs_stg3")
    assert bot.calls == [("@cs_stg3", 7)]

    now[0] = 41.0
    assert checker.is_member(7, "@cs_stg3")
    assert len(bot.calls) == 2


def test_negative_result_is_not_cached():
    bot = FakeTelegram()
    bot.status = "left"
    checker = MembershipChecker(bot)

    assert not checker.is_member(7, "@cs_stg3")
    bot.status = "member"
    assert checker.is_member(7, "@cs_stg3")
    assert len(bot.calls) == 2


def test_telegram_api_error_fails_closed_and_is_not_cached():
    bot = FakeTelegram()
    bot.error = ConnectionError("network unavailable")
    checker = MembershipChecker(bot)

    assert not checker.is_member(7, "@cs_stg3")
    bot.error = None
    assert checker.is_member(7, "@cs_stg3")
    assert len(bot.calls) == 2


def test_membership_cache_is_bounded():
    bot = FakeTelegram()
    checker = MembershipChecker(bot, cache_ttl=60, max_cache_size=2)

    for user_id in (1, 2, 3):
        assert checker.is_member(user_id, "@cs_stg3")
    assert len(checker._cache) == 2
    assert checker.is_member(1, "@cs_stg3")
    assert len(bot.calls) == 4
