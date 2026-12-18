"""Regression tests for #158: screen names become legal, unique Kotlin.

A screen name is used twice in generated code: as a class name (an identifier,
which cannot be escaped, only sanitised) and as a navigation route (inside a
string literal). Both must be legal Kotlin, and sanitising must not let two
screens collapse onto one file or one destination.
"""

import re

import pytest

from eostudio.codegen.compose import ComposeGenerator

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_COMPOSABLE = re.compile(r'composable\("([^"\\]*)"\) \{ (\w+)Screen\(navController\) \}')


def _generate(*names):
    screens = [{"name": n, "components": [{"type": "Text", "label": "hi"}]} for n in names]
    return ComposeGenerator().generate([], screens)


def _destinations(files):
    return _COMPOSABLE.findall(files["navigation/NavGraph.kt"])


def test_quote_and_dollar_in_screen_name_produce_legal_kotlin():
    files = _generate('Ho"me$x')
    nav = files["navigation/NavGraph.kt"]
    assert 'startDestination = "homex"' in nav
    assert _destinations(files) == [("homex", "Homex")]
    assert "screens/HomexScreen.kt" in files
    assert "fun HomexScreen(" in files["screens/HomexScreen.kt"]
    assert '"' not in "".join(re.findall(r'"([^"]*)"', nav)).replace("homex", "")


@pytest.mark.parametrize("name, cname, route", [
    ("Home", "Home", "home"),
    ("My App", "MyApp", "my_app"),
    ("user-profile", "UserProfile", "user_profile"),
    ("settings_page", "SettingsPage", "settings_page"),
    ("2fa", "_2fa", "2fa"),
    ('"$"', "Screen", "screen"),
    ("Ünïcode", "Ncode", "ncode"),
])
def test_names_sanitise_to_identifiers(name, cname, route):
    files = _generate(name)
    assert _destinations(files) == [(route, cname)]
    assert _IDENT.match(cname)


def test_sanitised_class_collision_gets_a_suffix_instead_of_overwriting():
    files = _generate("Home", 'Ho"me')
    assert _destinations(files) == [("home", "Home"), ("home2", "Home2")]
    assert {"screens/HomeScreen.kt", "screens/Home2Screen.kt"} <= set(files)


def test_case_only_difference_collides_and_gets_a_suffix():
    files = _generate("myapp", "MyApp")
    assert _destinations(files) == [("myapp", "Myapp"), ("myapp2", "Myapp2")]


def test_routes_are_deduplicated_independently_of_class_names():
    # A tab splits words for the class name, but the route maps only spaces
    # and hyphens to "_", so the tab is dropped: these differ as classes and
    # collide as routes.
    files = _generate("a\tb", "ab")
    assert _destinations(files) == [("ab", "AB"), ("ab2", "Ab")]


def test_suffix_skips_names_already_taken():
    files = _generate("Home", "Home2", "Home")
    assert _destinations(files) == [("home", "Home"), ("home2", "Home2"), ("home3", "Home3")]


def test_every_screen_gets_its_own_file():
    names = ["A b", "A-b", "a_b", "AB"]
    files = _generate(*names)
    screen_files = [f for f in files if f.startswith("screens/")]
    assert len(screen_files) == len(names)
    assert len({r for r, _ in _destinations(files)}) == len(names)
