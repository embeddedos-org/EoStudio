"""unused imports are found whatever the layout of the import statement."""

import pytest

from eostudio.core.ide.code_intelligence import CodeIntelligence


@pytest.mark.parametrize(
    ("source", "unused"),
    [
        ("from os import (\n    path,\n    sep,\n)\nprint(path)\n", ["sep"]),
        ("from os import path, \\\n    sep\nprint(path)\n", ["sep"]),
        ("import sys; print(sys.argv)\n", []),
        ("import json  # json is needed later\n", ["json"]),
        ("import os.path\nprint(os.path.sep)\n", []),
        ("import json as j\nj.dumps(1)\n", []),
        ("from os import path\n__all__ = ['path']\n", []),
        ("from os import PathLike\ndef f(p: 'PathLike[str]'): ...\n", []),
        ("import functools\n@functools.cache\ndef f(): ...\n", []),
    ],
)
def test_unused_imports(tmp_path, source, unused):
    path = tmp_path / "example.py"
    path.write_text(source, encoding="utf-8")
    found = [d.message for d in CodeIntelligence().diagnose(str(path)) if d.code == "W003"]
    assert found == [f"'{name}' imported but unused" for name in unused]
