"""Dictation for JavaScript gives JavaScript for every kind of statement."""

import pytest

from eostudio.core.ai.voice_to_code import VoiceToCode

# One phrase for each kind of statement the dictation parser knows.
DICTATIONS = [
    (
        "define a function called get user",
        "function getUser() {\n    \n}\n",
        "def get_user():\n    pass\n",
    ),
    (
        "create a class called user manager",
        "class UserManager {\n    constructor() {\n    }\n}\n",
        "class UserManager:\n    def __init__(self):\n        pass\n",
    ),
    (
        "import requests",
        "import { requests } from './requests';\n",
        "import requests\n",
    ),
    (
        "print total",
        "console.log(total);\n",
        "print(total)\n",
    ),
    (
        "for loop over items",
        "for (const item of items) {\n    \n}\n",
        "for item in items:\n    pass\n",
    ),
    (
        "if status equals 200",
        "if (status === 200) {\n    \n}\n",
        "if status == 200:\n    pass\n",
    ),
    (
        "return total",
        "return total;\n",
        "return total\n",
    ),
    (
        "assign count to 5",
        "const count = 5;\n",
        "count = 5\n",
    ),
]


def _dictate(language, text):
    return VoiceToCode(language=language).process_text(text).generated_code


@pytest.mark.parametrize("text, script, python", DICTATIONS, ids=[d[0] for d in DICTATIONS])
def test_javascript_dictation_is_javascript(text, script, python):
    assert _dictate("javascript", text) == script


@pytest.mark.parametrize("text, script, python", DICTATIONS, ids=[d[0] for d in DICTATIONS])
def test_typescript_and_python_dictation_are_unchanged(text, script, python):
    assert _dictate("typescript", text) == script
    assert _dictate("python", text) == python
