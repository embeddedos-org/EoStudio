"""Tests for project settings defaults surviving from_dict round-trip."""
from __future__ import annotations

from eostudio.formats.project import EoStudioProject


class TestProjectSettingsDefault:
    def test_from_dict_no_settings_key_has_defaults(self):
        """from_dict({}) must populate settings with the same defaults
        as the constructor, not an empty dict."""
        project = EoStudioProject.from_dict({"name": "test"})
        expected = EoStudioProject().settings
        for key, value in expected.items():
            assert key in project.settings, f"missing default setting {key!r}"
            assert project.settings[key] == value

    def test_from_dict_partial_settings_merges_defaults(self):
        """Saved settings that override only some keys must still carry
        the remaining defaults."""
        project = EoStudioProject.from_dict({
            "name": "test",
            "settings": {"units": "inch", "theme": "light"},
        })
        assert project.settings["units"] == "inch"
        assert project.settings["theme"] == "light"
        assert project.settings["grid_size"] == 10.0
        assert project.settings["ai_endpoint"] == ""
        assert project.settings["ai_model"] == "gpt-4"

    def test_round_trip_preserves_settings(self, tmp_path):
        """save → load must preserve custom + default settings."""
        project = EoStudioProject(name="round-trip")
        project.settings["units"] = "inch"
        path = str(tmp_path / "test.EoStudio")
        project.save(path)

        loaded = EoStudioProject.load(path)
        assert loaded.settings["units"] == "inch"
        assert loaded.settings["grid_size"] == 10.0
        assert loaded.settings["theme"] == "dark"
