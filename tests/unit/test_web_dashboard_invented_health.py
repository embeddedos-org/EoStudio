"""The web dashboard shows only states it has looked up."""

import re

import pytest

from eostudio.core.ui.dashboard import TerminalDashboard, WebDashboard


@pytest.fixture
def page(tmp_path, monkeypatch):
    def render(openai="", anthropic="", ollama=False):
        monkeypatch.setenv("OPENAI_API_KEY", openai)
        monkeypatch.setenv("ANTHROPIC_API_KEY", anthropic)
        monkeypatch.setattr(TerminalDashboard, "_check_ollama", lambda self: ollama)
        return WebDashboard._generate_html(str(tmp_path), None)

    return render


def _models(html):
    card = html.split("AI Models</div>")[1].split("<!-- Health Card -->")[0]
    return re.findall(r'</span>([^<]+)</span>\s*<span class="badge [\w-]+">([^<]+)<', card)


def test_no_score_is_invented(page):
    html = page()
    for invented in ("88/100", "100/100", ">Passing<", "72%"):
        assert invented not in html
    assert html.count("Not measured") == 3


def test_models_without_keys_are_not_active(page):
    assert _models(page()) == [("OpenAI", "No key"), ("Anthropic", "No key"), ("Ollama (local)", "Not running")]


def test_models_that_are_set_up(page):
    html = page(openai="sk-test", anthropic="sk-test", ollama=True)
    assert [state for _, state in _models(html)] == ["Key set", "Key set", "Running"]
    assert "sk-test" not in html
