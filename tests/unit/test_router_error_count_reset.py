"""MultiModelRouter drops a model after three errors in a row, not three in total."""

from __future__ import annotations

import pytest

from eostudio.core.ai.multi_model_router import MultiModelRouter, RouterConfig, TaskType


@pytest.fixture
def router(monkeypatch):
    router = MultiModelRouter(RouterConfig(enable_fallback=False))
    router._openai_client = object()
    router.healthy = True

    def dispatch(name, messages, profile):
        if not router.healthy:
            raise ConnectionError("temporary")
        return name

    monkeypatch.setattr(router, "_dispatch", dispatch)
    return router


def _fail(router):
    router.healthy = False
    with pytest.raises(ConnectionError):
        router.complete("x", task=TaskType.CODE_GENERATION)
    router.healthy = True


def test_success_clears_earlier_errors(router):
    for _ in range(3):
        _fail(router)
        assert router.complete("x", task=TaskType.CODE_GENERATION) == "gpt-4.1"
    assert router.select_model(TaskType.CODE_GENERATION) == "gpt-4.1"
    assert router.stats()["models"]["gpt-4.1"]["errors"] == 0


def test_three_errors_in_a_row_still_drop_the_model(router):
    for _ in range(3):
        _fail(router)
    assert router.stats()["models"]["gpt-4.1"]["available"] is False
