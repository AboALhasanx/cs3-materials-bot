"""Bounded, short-lived membership checks for Telegram channels."""

from __future__ import annotations

import logging
import threading
import time
from collections import OrderedDict
from typing import Callable

_MEMBER_STATUSES = frozenset({"member", "administrator", "creator"})


class MembershipChecker:
    """Cache positive membership results without allowing stale growth."""

    def __init__(
        self,
        bot,
        *,
        cache_ttl: float = 60.0,
        max_cache_size: int = 4096,
        clock: Callable[[], float] = time.monotonic,
        logger: logging.Logger | None = None,
    ):
        self.bot = bot
        self.cache_ttl = max(0.0, float(cache_ttl))
        self.max_cache_size = max(0, int(max_cache_size))
        self._clock = clock
        self._logger = logger or logging.getLogger(__name__)
        self._cache: OrderedDict[tuple[int, str], float] = OrderedDict()
        self._lock = threading.Lock()

    def _cached_member(self, key: tuple[int, str], now: float) -> bool:
        if self.cache_ttl <= 0 or self.max_cache_size <= 0:
            return False
        with self._lock:
            expires_at = self._cache.get(key)
            if expires_at is None:
                return False
            if expires_at <= now:
                self._cache.pop(key, None)
                return False
            self._cache.move_to_end(key)
            return True

    def _cache_positive(self, key: tuple[int, str], now: float) -> None:
        if self.cache_ttl <= 0 or self.max_cache_size <= 0:
            return
        with self._lock:
            self._cache[key] = now + self.cache_ttl
            self._cache.move_to_end(key)
            while len(self._cache) > self.max_cache_size:
                self._cache.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

    def is_member(self, user_id: int, chat_id: str | int) -> bool:
        key = (int(user_id), str(chat_id))
        now = self._clock()
        if self._cached_member(key, now):
            return True

        try:
            member = self.bot.get_chat_member(chat_id, user_id)
        except Exception as exc:
            # Fail closed: a Telegram API outage must never grant access.
            self._logger.warning(
                "Membership lookup failed (%s) for channel %s",
                type(exc).__name__,
                chat_id,
            )
            return False

        status = getattr(member, "status", None)
        if status is None and isinstance(member, dict):
            status = member.get("status")
        is_member = status in _MEMBER_STATUSES
        if is_member:
            self._cache_positive(key, now)
        return is_member
