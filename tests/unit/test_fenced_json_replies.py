"""Model replies wrapped in a Markdown code fence are parsed like bare JSON."""

import json

import pytest

from eostudio.core.ai.agent import DesignAgent
from eostudio.core.ai.generator import AIDesignGenerator
from eostudio.core.ai.generator_pro import AIDesignGeneratorPro
from eostudio.core.ai.llm_client import LLMClient
from eostudio.core.ai.simulator import AISimulator
from eostudio.core.specs.spec_engine import SpecEngine

UI = {"name": "Login", "components": [{"type": "Button", "label": "Sign in"}], "layout": "vertical"}


class _Client(LLMClient):
    def __init__(self, reply):
        super().__init__()
        self.reply = reply

    def chat(self, messages):
        return self.reply


def _fence(data, before="", lang="json"):
    return f"{before}```{lang}\n{json.dumps(data, indent=2)}\n```\n"


@pytest.mark.parametrize("reply", [_fence(UI), _fence(UI, lang=""), _fence(UI, before="Here is the design:\n\n")])
def test_text_to_ui_reads_a_fenced_reply(reply):
    assert AIDesignGenerator(_Client(reply)).text_to_ui("login") == UI


def test_other_callers_read_a_fenced_reply():
    assert _Client(_fence(UI)).chat_json([]) == UI
    assert AIDesignGeneratorPro(_Client(_fence(UI))).text_to_animated_ui("login")["name"] == "Login"
    gains = {"controller_type": "PI", "gains": {"Kp": 2}}
    assert AISimulator(_Client(_fence(gains))).recommend_controller("motor") == gains
    requirement = {"id": "R1", "title": "Sign in", "description": "d"}
    assert SpecEngine(_Client(_fence([requirement]))).generate_requirements("app")[0].id == "R1"
    agent = DesignAgent()
    agent._client = _Client(_fence(["Add contrast"]))
    assert agent.suggest_improvements({}) == ["Add contrast"]


def test_code_fences_inside_the_json_are_kept():
    files = {"README.md": "```bash\nnpm test\n```\n"}
    assert _Client(_fence(files)).chat_json([]) == files


def test_reply_without_json_still_falls_back():
    assert _Client("sorry").chat_json([]) == {"error": "parse error", "raw": "sorry"}
    assert AIDesignGenerator(_Client("```\nsorry\n```")).text_to_ui("x")["metadata"] == {"source": "fallback"}
