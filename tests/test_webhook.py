from app import UpdateDeduplicator, create_app


class FakeBot:
    def __init__(self):
        self.updates = []

    def process_new_updates(self, updates):
        self.updates.extend(updates)


def _client(secret="test_secret_123"):
    bot = FakeBot()
    app = create_app(bot, secret_provider=lambda: secret)
    app.config.update(TESTING=True)
    return app.test_client(), bot


def test_health_is_public_and_does_not_require_bot_token():
    client, _ = _client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_readiness_passes_when_bot_is_available():
    client, _ = _client()
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}


def test_webhook_rejects_wrong_secret():
    client, bot = _client()
    response = client.post(
        "/webhook",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"},
    )
    assert response.status_code == 401
    assert bot.updates == []


def test_webhook_processes_valid_update_once():
    client, bot = _client()
    headers = {"X-Telegram-Bot-Api-Secret-Token": "test_secret_123"}
    payload = {"update_id": 42}

    first = client.post("/webhook", json=payload, headers=headers)
    second = client.post("/webhook", json=payload, headers=headers)

    assert first.status_code == 200
    assert first.get_json() == {"ok": True}
    assert second.status_code == 200
    assert second.get_json() == {"ok": True, "duplicate": True}
    assert len(bot.updates) == 1
    assert bot.updates[0].update_id == 42


def test_webhook_does_not_acknowledge_an_in_flight_duplicate():
    bot = FakeBot()
    dedup = UpdateDeduplicator()
    assert dedup.reserve(42) == "reserved"
    app = create_app(
        bot,
        secret_provider=lambda: "test_secret_123",
        deduplicator=dedup,
    )
    app.config.update(TESTING=True)
    response = app.test_client().post(
        "/webhook",
        json={"update_id": 42},
        headers={"X-Telegram-Bot-Api-Secret-Token": "test_secret_123"},
    )

    assert response.status_code == 503
    assert response.headers["Retry-After"] == "1"
    assert bot.updates == []


def test_webhook_releases_update_after_processing_failure():
    class FailingBot(FakeBot):
        def process_new_updates(self, updates):
            raise RuntimeError("processing failed")

    bot = FailingBot()
    dedup = UpdateDeduplicator()
    app = create_app(
        bot,
        secret_provider=lambda: "test_secret_123",
        deduplicator=dedup,
    )
    app.config.update(TESTING=True)
    client = app.test_client()
    headers = {"X-Telegram-Bot-Api-Secret-Token": "test_secret_123"}

    response = client.post("/webhook", json={"update_id": 9}, headers=headers)
    assert response.status_code == 500
    assert dedup.reserve(9) == "reserved"


def test_invalid_webhook_secret_configuration_fails_closed():
    client, bot = _client(secret="not valid!")
    response = client.post(
        "/webhook",
        json={"update_id": 1},
        headers={"X-Telegram-Bot-Api-Secret-Token": "not valid!"},
    )
    assert response.status_code == 500
    assert bot.updates == []
