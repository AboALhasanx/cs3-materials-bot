"""Flask webhook entrypoint for Vercel and other serverless hosts."""

from __future__ import annotations

import hmac
import json
import logging
import os
import threading
import time
from collections import OrderedDict
from typing import Callable

from flask import Flask, jsonify, request
from telebot.types import Update

logger = logging.getLogger("cs3.webhook")


class UpdateDeduplicator:
    """Bounded per-instance cache for completed and in-flight updates."""

    def __init__(
        self,
        *,
        ttl_seconds: float = 600,
        max_size: int = 2048,
        clock: Callable[[], float] = time.monotonic,
    ):
        self.ttl_seconds = max(0.0, float(ttl_seconds))
        self.max_size = max(1, int(max_size))
        self._clock = clock
        self._items: OrderedDict[int, float] = OrderedDict()
        self._in_flight: set[int] = set()
        self._lock = threading.Lock()

    def reserve(self, update_id: int) -> str:
        """Return ``reserved``, ``in_flight`` or ``duplicate``."""
        now = self._clock()
        with self._lock:
            while self._items:
                oldest_id, added_at = next(iter(self._items.items()))
                if now - added_at < self.ttl_seconds:
                    break
                self._items.pop(oldest_id, None)
            if update_id in self._items:
                return "duplicate"
            if update_id in self._in_flight:
                return "in_flight"
            self._in_flight.add(update_id)
            return "reserved"

    def complete(self, update_id: int) -> None:
        now = self._clock()
        with self._lock:
            self._in_flight.discard(update_id)
            self._items[update_id] = now
            self._items.move_to_end(update_id)
            while len(self._items) > self.max_size:
                self._items.popitem(last=False)

    def release(self, update_id: int) -> None:
        with self._lock:
            self._in_flight.discard(update_id)


def _valid_secret(value: str) -> bool:
    return bool(value) and len(value) <= 256 and all(
        (char.isascii() and char.isalnum()) or char in "_-" for char in value
    )


def _load_bot():
    # Import lazily so health checks and unit tests don't require bot secrets.
    from main import bot

    return bot


def create_app(
    bot=None,
    *,
    secret_provider: Callable[[], str] | None = None,
    deduplicator: UpdateDeduplicator | None = None,
) -> Flask:
    app = Flask(__name__)
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    state = {
        "bot": bot,
        "dedup": deduplicator or UpdateDeduplicator(),
    }
    get_secret = secret_provider or (
        lambda: os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
    )

    @app.get("/")
    @app.get("/health")
    @app.get("/api/health")
    def health():
        return jsonify(status="ok"), 200

    @app.get("/ready")
    def readiness():
        try:
            state["bot"] = state["bot"] or _load_bot()
        except Exception as exc:
            logger.error("Bot startup check failed (%s)", type(exc).__name__)
            return jsonify(status="error", error="bot_not_ready"), 503
        return jsonify(status="ok"), 200

    @app.post("/webhook")
    @app.post("/api/webhook")
    def telegram_webhook():
        secret = get_secret()
        if not _valid_secret(secret):
            logger.error("Webhook secret is missing or invalid")
            return jsonify(ok=False, error="server_misconfigured"), 500

        provided = request.headers.get(
            "X-Telegram-Bot-Api-Secret-Token", ""
        )
        if not provided or not hmac.compare_digest(provided, secret):
            return jsonify(ok=False, error="unauthorized"), 401

        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify(ok=False, error="invalid_payload"), 400
        update_id = payload.get("update_id")
        if not isinstance(update_id, int) or isinstance(update_id, bool):
            return jsonify(ok=False, error="invalid_update_id"), 400

        dedup: UpdateDeduplicator = state["dedup"]
        reservation = dedup.reserve(update_id)
        if reservation == "duplicate":
            return jsonify(ok=True, duplicate=True), 200
        if reservation == "in_flight":
            response = jsonify(ok=False, error="update_in_progress")
            response.headers["Retry-After"] = "1"
            return response, 503

        try:
            telegram_bot = state["bot"] or _load_bot()
            update = Update.de_json(json.dumps(payload, ensure_ascii=False))
            telegram_bot.process_new_updates([update])
        except Exception as exc:
            dedup.release(update_id)
            logger.error("Webhook update processing failed (%s)", type(exc).__name__)
            return jsonify(ok=False, error="update_processing_failed"), 500

        dedup.complete(update_id)
        return jsonify(ok=True), 200

    return app


app = create_app()
