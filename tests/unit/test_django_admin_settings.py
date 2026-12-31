"""The generated Django project enables the admin, so its settings must include what the admin requires."""

import pytest

from eostudio.codegen.webapp import WebAppGenerator


@pytest.fixture
def settings():
    source = WebAppGenerator(backend="django").generate([], "Shop")["backend/shop/settings.py"]
    namespace = {"__file__": "settings.py"}
    exec(source, namespace)
    return namespace


@pytest.mark.parametrize("app", ["auth", "contenttypes", "messages", "sessions", "staticfiles"])
def test_apps_the_admin_depends_on_are_installed(settings, app):
    assert f"django.contrib.{app}" in settings["INSTALLED_APPS"]


def test_middleware_the_admin_depends_on_is_active_in_order(settings):
    middleware = settings["MIDDLEWARE"]
    needed = [
        "django.contrib.sessions.middleware.SessionMiddleware",
        "django.contrib.auth.middleware.AuthenticationMiddleware",
        "django.contrib.messages.middleware.MessageMiddleware",
    ]

    assert [name for name in middleware if name in needed] == needed
    assert middleware[0] == "corsheaders.middleware.CorsMiddleware"


def test_templates_are_configured_for_the_admin(settings):
    (engine,) = settings.get("TEMPLATES", [{}])

    assert engine.get("BACKEND") == "django.template.backends.django.DjangoTemplates"
    assert engine["APP_DIRS"] is True
    processors = engine["OPTIONS"]["context_processors"]
    assert "django.template.context_processors.request" in processors
    assert "django.contrib.auth.context_processors.auth" in processors
    assert "django.contrib.messages.context_processors.messages" in processors
