"""AIOrchestrator.chat() sends earlier turns of the conversation to the model."""

from eostudio.core.ai.orchestrator import AIOrchestrator


class _Router:
    def __init__(self):
        self.calls = []

    def complete(self, prompt, **kwargs):
        self.calls.append(kwargs.get("messages"))
        return f"reply {len(self.calls)}"

    def select_model(self, task, complexity=5):
        return "mock"


def _chat(tmp_path, *texts):
    router = _Router()
    orchestrator = AIOrchestrator(str(tmp_path), router=router)
    for text in texts:
        orchestrator.chat(text, use_rag=False)
    return router.calls


def test_second_turn_carries_the_first(tmp_path):
    messages = _chat(tmp_path, "My name is Ada", "What is my name?")[1]
    assert messages[0]["role"] == "system"
    assert [(m["role"], m["content"]) for m in messages[1:]] == [
        ("user", "My name is Ada"),
        ("assistant", "reply 1"),
        ("user", "What is my name?"),
    ]


def test_message_over_the_token_budget_is_still_sent(tmp_path):
    big = "x" * 60_000
    messages = _chat(tmp_path, big)[0]
    assert [m["role"] for m in messages] == ["system", "user"]
    assert messages[1]["content"] == big
