"""import_dxf() reads drawings whose text is in a Windows code page, not UTF-8."""

from __future__ import annotations

import pytest

from eostudio.formats.dxf import export_dxf, import_dxf


def _drawing(tmp_path, layer, encoding, code_page=None, newline="\n"):
    path = tmp_path / "drawing.dxf"
    export_dxf([{"type": "LINE", "layer": layer, "x2": 10.0}], str(path))
    text = path.read_text(encoding="utf-8")
    if code_page:
        text = text.replace("AC1009\n", f"AC1009\n  9\n$DWGCODEPAGE\n  3\n{code_page}\n", 1)
    path.write_bytes(text.replace("\n", newline).encode(encoding))
    return str(path)


@pytest.mark.parametrize(
    ("layer", "encoding", "code_page"),
    [
        ("Ma\u00dfe", "utf-8", None),
        ("Ma\u00dfe", "cp1252", None),
        ("Ma\u00dfe", "cp1252", "ANSI_1252"),
        ("\u0421\u0442\u0435\u043d\u044b", "cp1251", "ANSI_1251"),
        ("Ma\u00dfe", "cp1252", "ANSI_99999"),
    ],
)
@pytest.mark.parametrize("newline", ["\n", "\r\n"])
def test_layer_names_are_decoded(tmp_path, layer, encoding, code_page, newline):
    (line,) = import_dxf(_drawing(tmp_path, layer, encoding, code_page, newline))
    assert (line["layer"], line["x2"]) == (layer, 10.0)
