"""LLMClient.complete() exists and serves the helpers that are built on it."""

import pytest

from eostudio.core.ai.chat_panel import ChatPanel
from eostudio.core.ai.code_assistant import CodeAssistant
from eostudio.core.ai.code_review import CodeReviewer
from eostudio.core.ai.doc_generator import DocGenerator
from eostudio.core.ai.llm_client import LLMClient, LLMConfig
from eostudio.core.ai.test_generator import TestGenerator as Generator


class _Client(LLMClient):
    """A backend that implements chat(), as LLMClient asks subclasses to."""

    def chat(self, messages):
        self.sent = messages
        return "reply"


@pytest.mark.parametrize(
    "call",
    [
        lambda c: ChatPanel(c).send_message("hi"),
        lambda c: CodeAssistant(c).explain("x = 1", "python"),
        lambda c: CodeReviewer(c).review_file("x = 1", "a.py").summary,
        lambda c: DocGenerator(c).generate_changelog("abc fix"),
        lambda c: Generator(c).generate_unit_tests("x = 1", "a.py")[0].code,
    ],
    ids=["ChatPanel", "CodeAssistant", "CodeReviewer", "DocGenerator", "TestGenerator"],
)
def test_helpers_reach_the_backend(call):
    assert call(_Client()) == "reply"


def test_complete_sends_the_system_prompt_and_a_sanitized_prompt():
    client = _Client(LLMConfig(system_prompt="be brief"))
    client.complete("a\0b")
    assert client.sent == [{"role": "system", "content": "be brief"}, {"role": "user", "content": "ab"}]
