"""ConfigManager.validate must reject booleans where integers are expected.

Python's ``isinstance(True, int)`` returns ``True`` because ``bool`` is a
subclass of ``int``.  Without an explicit bool guard, ``validate()`` accepts
``True`` / ``False`` for int-typed keys such as ``editor.fontSize``, letting
a font size of 1 or 0 pixel slip through silently.
"""

import pytest

from eostudio.core.ide.config_manager import ConfigManager, ConfigSchema


@pytest.fixture()
def cfg():
    mgr = ConfigManager()
    return mgr


class TestBoolIntValidation:
    @pytest.mark.parametrize("value", [True, False])
    def test_bool_rejected_for_int_schema(self, cfg, value):
        """True/False must not pass validation for an int-typed key."""
        assert cfg.validate("editor.fontSize", value) is False

    @pytest.mark.parametrize("value", [True, False])
    def test_bool_accepted_for_bool_schema(self, cfg, value):
        """True/False must still pass validation for a bool-typed key."""
        assert cfg.validate("editor.insertSpaces", value) is True

    def test_int_rejected_for_bool_schema(self, cfg):
        """Plain integers must not pass validation for a bool-typed key."""
        assert cfg.validate("editor.insertSpaces", 0) is False
        assert cfg.validate("editor.insertSpaces", 1) is False

    def test_int_accepted_for_int_schema(self, cfg):
        """Plain integers must still pass validation for an int-typed key."""
        assert cfg.validate("editor.fontSize", 14) is True
        assert cfg.validate("editor.fontSize", 1) is True

    @pytest.mark.parametrize("value", [True, False])
    def test_set_rejects_bool_for_int_key(self, cfg, value, tmp_path):
        """ConfigManager.set() must raise ValueError for bool on int key."""
        cfg.set_workspace_path(str(tmp_path))
        with pytest.raises(ValueError, match="Invalid value"):
            cfg.set("editor.fontSize", value)
