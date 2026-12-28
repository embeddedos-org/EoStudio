import gc
import os
import sys

import pytest

tk = pytest.importorskip("tkinter", reason="the chat panel needs tkinter")

from eostudio.core.ai.llm_client import LLMClient  # noqa: E402
from eostudio.gui.dialogs.ai_chat import AIChatDialog  # noqa: E402


@pytest.fixture
def root():
    if sys.platform == "darwin" and os.environ.get("CI"):
        pytest.skip("no window server on macOS CI runners")
    try:
        r = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"no display available: {exc}")
    r.withdraw()
    yield r
    r.destroy()
    gc.collect()  # free the interpreter here: Tcl aborts if another thread's collection does it


@pytest.fixture
def requests(monkeypatch):
    """Answer every chat request, and record the messages that were sent."""
    sent = []

    def chat(self, messages):
        sent.append(messages)
        return "reply from the model"

    monkeypatch.setattr(LLMClient, "chat", chat)
    return sent


def test_messages_go_to_the_model_with_the_editor_prompt(root, requests):
    panel = AIChatDialog(root, editor_context="cad")
    panel._send_prompt("How do I create a gear?")
    assert panel._messages[-1] == {"role": "assistant", "content": "reply from the model"}
    assert "CAD" in requests[0][0]["content"]


def test_changing_the_editor_changes_the_system_prompt(root, requests):
    panel = AIChatDialog(root, editor_context="cad")
    panel.set_editor_context("simulation")
    panel._send_prompt("hello")
    assert "simulation" in requests[0][0]["content"]


def test_a_cleared_conversation_is_not_sent_again(root, requests):
    panel = AIChatDialog(root, editor_context="cad")
    panel._send_prompt("first")
    panel._clear_conversation()
    panel._send_prompt("second")
    assert [m["content"] for m in requests[1] if m["role"] == "user"] == ["second"]


def test_canned_reply_when_the_model_is_unreachable(root, monkeypatch):
    def fail(self, messages):
        raise ConnectionError("no backend")

    monkeypatch.setattr(LLMClient, "chat", fail)
    panel = AIChatDialog(root, editor_context="cad")
    panel._send_prompt("help")
    assert "I can assist with design tasks" in panel._messages[-1]["content"]
