import inspect

import term1_keyboard
import term2_keyboard
from services.content_registry import ContentRegistry


def _keyboard_labels(module):
    labels = set()
    for name, function in inspect.getmembers(module, inspect.isfunction):
        if not name.endswith("_buttons"):
            continue
        markup = function()
        labels.update(
            button["text"]
            for row in markup.keyboard
            for button in row
        )
    return labels


def _markup_labels(markup):
    return {
        button["text"]
        for row in markup.keyboard
        for button in row
    }


def test_every_content_catalog_button_exists_in_a_subject_keyboard():
    catalog_labels = set(ContentRegistry().button_to_command)
    keyboard_labels = _keyboard_labels(term1_keyboard) | _keyboard_labels(
        term2_keyboard
    )
    keyboard_labels |= _markup_labels(term1_keyboard.main_term1_keyboard())
    keyboard_labels |= _markup_labels(term2_keyboard.main_term2_keyboard())

    assert catalog_labels <= keyboard_labels
