import json

from services.content_registry import ContentRegistry


def test_registry_does_not_route_inactive_items(tmp_path):
    path = tmp_path / "content_items.json"
    path.write_text(
        json.dumps(
            [
                {
                    "button_label": "active button",
                    "command_key": "active_command",
                    "active": True,
                    "channel_key": "cs_stg3",
                    "message_ids": [1],
                },
                {
                    "button_label": "inactive button",
                    "command_key": "inactive_command",
                    "active": False,
                    "channel_key": "cs_stg3",
                    "message_ids": [],
                },
            ]
        ),
        encoding="utf-8",
    )

    registry = ContentRegistry(str(path))

    assert registry.get_command_for_button("active button") == "active_command"
    assert registry.get_command_for_button("inactive button") is None
    assert registry.get_content_for_command("inactive_command") is None
