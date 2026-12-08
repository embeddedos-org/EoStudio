"""Tests for project settings defaults surviving from_dict round-trip."""

from __future__ import annotations

import pytest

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
        project = EoStudioProject.from_dict(
            {
                "name": "test",
                "settings": {"units": "inch", "theme": "light"},
            }
        )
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

    def test_from_dict_null_settings_uses_defaults(self):
        """A project written with "settings": null must load.

        json.dump of a project whose settings were set to None produces
        `"settings": null`; dictionary unpacking then raised
        TypeError: 'NoneType' object is not a mapping and the file could
        not be opened at all.
        """
        project = EoStudioProject.from_dict({"name": "test", "settings": None})
        assert project.settings == EoStudioProject().settings

    def test_null_settings_survives_a_real_save_load_round_trip(self, tmp_path):
        """The null case reaches from_dict through load(), not just directly."""
        import json

        path = tmp_path / "null.EoStudio"
        path.write_text(json.dumps({"name": "n", "settings": None}), encoding="utf-8")
        loaded = EoStudioProject.load(str(path))
        assert loaded.settings["grid_size"] == 10.0

    @pytest.mark.parametrize("bad", [[["grid_size", 99]], ["a", "b"], "grid_size=99", 42, True])
    def test_from_dict_rejects_non_mapping_settings(self, bad):
        """A corrupt settings type is rejected by name, not by a bare
        TypeError raised from inside a dict-unpacking expression.

        The message must name the offending type: "it is not a mapping" sends
        a caller looking at the wrong thing when the real answer is that they
        wrote a list.
        """
        with pytest.raises(TypeError, match="must be a mapping or null") as exc:
            EoStudioProject.from_dict({"name": "test", "settings": bad})
        assert type(bad).__name__ in str(exc.value), (
            f"message must name the offending type {type(bad).__name__!r}, got {str(exc.value)!r}"
        )

    def test_mapping_subclasses_are_accepted(self):
        """The guard tests for Mapping, not dict, so a Mapping that is not a
        dict (what a custom loader may hand back) still merges."""
        from collections import ChainMap

        project = EoStudioProject.from_dict({"name": "test", "settings": ChainMap({"units": "inch"})})
        assert project.settings["units"] == "inch"
        assert project.settings["grid_size"] == 10.0
