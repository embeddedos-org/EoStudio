"""The Django template's settings hold what django.contrib.admin requires."""

from __future__ import annotations

from eostudio.core.scaffold import TemplateRegistry


def _settings():
    source = TemplateRegistry().get("django").files["config/settings.py"]
    values = {"__file__": "config/settings.py"}
    exec(compile(source, "settings.py", "exec"), values)
    return values


def test_admin_requirements_are_met():
    settings = _settings()
    assert "django.contrib.admin" in settings["INSTALLED_APPS"]
    middleware = settings["MIDDLEWARE"]
    session = middleware.index("django.contrib.sessions.middleware.SessionMiddleware")
    assert session < middleware.index("django.contrib.auth.middleware.AuthenticationMiddleware")
    assert "django.contrib.messages.middleware.MessageMiddleware" in middleware
    (templates,) = settings["TEMPLATES"]
    assert templates["BACKEND"] == "django.template.backends.django.DjangoTemplates"
    assert templates["APP_DIRS"] is True
    assert set(templates["OPTIONS"]["context_processors"]) == {
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    }


def test_staticfiles_app_has_a_url():
    settings = _settings()
    assert "django.contrib.staticfiles" in settings["INSTALLED_APPS"]
    assert settings["STATIC_URL"] == "static/"
