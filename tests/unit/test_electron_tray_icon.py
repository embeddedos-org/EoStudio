"""The Electron main process only loads files that the export contains."""

import base64
import re
import struct
import zlib

from eostudio.codegen.desktop import DesktopAppGenerator

FILES = DesktopAppGenerator("electron").generate([{"name": "Home", "components": []}])


def test_every_loaded_file_is_generated():
    names = re.findall(r"path\.join\(__dirname, '([^']+)'\)", FILES["main.js"])
    assert "preload.js" in names
    assert [n for n in names if n not in FILES] == []


def test_tray_icon_is_a_complete_png():
    data = base64.b64decode(re.search(r"data:image/png;base64,([^']+)'", FILES["main.js"]).group(1))
    assert data.startswith(b"\x89PNG\r\n\x1a\n")
    pos, chunks = 8, {}
    while pos < len(data):
        (size,), kind = struct.unpack(">I", data[pos : pos + 4]), data[pos + 4 : pos + 8]
        body = data[pos + 8 : pos + 8 + size]
        assert struct.unpack(">I", data[pos + 8 + size : pos + 12 + size]) == (zlib.crc32(kind + body),)
        chunks[kind] = body
        pos += 12 + size
    assert struct.unpack(">II", chunks[b"IHDR"][:8]) == (16, 16)
    assert len(zlib.decompress(chunks[b"IDAT"])) == 16 * (1 + 16 * 4)
    assert b"IEND" in chunks
