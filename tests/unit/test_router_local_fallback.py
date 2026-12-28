"""MultiModelRouter.complete() walks the documented primary -> secondary -> local chain."""

import pytest

from eostudio.core.ai.multi_model_router import MultiModelRouter, RouterConfig


def _router(working, **config):
    router = MultiModelRouter(RouterConfig(**config))
    tried = []

    def dispatch(model, messages, profile):
        tried.append(model)
        if model in working:
            return f"from {model}"
        raise RuntimeError(f"{model} is down")

    router._dispatch = dispatch
    return router, tried


def test_local_model_answers_when_both_hosted_models_fail():
    router, tried = _router({"llama3"})
    assert router.complete("hi", model_override="gpt-4.1") == "from llama3"
    assert tried == ["gpt-4.1", "gpt-4.1-nano", "llama3"]


def test_first_error_is_raised_when_every_model_fails():
    router, tried = _router(set())
    with pytest.raises(RuntimeError, match="^gpt-4.1 is down"):
        router.complete("hi", model_override="gpt-4.1")
    assert tried == ["gpt-4.1", "gpt-4.1-nano", "llama3"]


def test_fallback_can_be_turned_off():
    router, tried = _router({"llama3"}, enable_fallback=False)
    with pytest.raises(RuntimeError):
        router.complete("hi", model_override="gpt-4.1")
    assert tried == ["gpt-4.1"]


def test_a_model_named_twice_in_the_config_is_tried_once():
    router, tried = _router(set(), fallback_model="llama3", local_model="llama3")
    with pytest.raises(RuntimeError, match="^gpt-4.1 is down"):
        router.complete("hi", model_override="gpt-4.1")
    assert tried == ["gpt-4.1", "llama3"]
