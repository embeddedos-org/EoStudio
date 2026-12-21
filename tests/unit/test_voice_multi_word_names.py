"""Dictated function and class names keep all of their words."""

import pytest

from eostudio.core.ai.voice_to_code import VoiceToCode


@pytest.mark.parametrize(
    "language, text, expected",
    [
        ("python", "define a function called calculate total", "def calculate_total():"),
        ("python", "define a method named get user by id", "def get_user_by_id():"),
        ("python", "create a class called user manager", "class UserManager:"),
        ("typescript", "define a function called calculate total", "function calculateTotal() {"),
        ("rust", "define a function called calculate total", "fn calculate_total() {"),
        ("python", "define a function called total that adds two numbers", "def total():"),
        ("python", "define a function called get_user", "def get_user():"),
        ("python", "create a class called UserManager", "class UserManager:"),
        ("python", "define function greet", "def greet():"),
    ],
)
def test_dictated_name(language, text, expected):
    code = VoiceToCode(language=language).process_text(text).generated_code
    assert code.splitlines()[0] == expected
