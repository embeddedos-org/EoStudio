"""Projects from the EoStudio Web Launchpad (web/launchpad).

The launchpad exports ``.EoStudio`` files: an ordinary EoStudio project whose
``metadata["launchpad"]`` holds the program (blocks and generated MicroPython),
and whose ``components`` list the hardware design (one entry per part, with the
pins it uses). This module reads them on the desktop, writes the program and a
parts list to disk, and can save the program to a MicroPython board over a
serial port, the same way the launchpad does in the browser (raw REPL).
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from eostudio.formats.project import EoStudioProject

FORMAT_VERSION = 1


class LaunchpadError(ValueError):
    """The file is not a launchpad project this version can read."""


@dataclass
class LaunchpadProject:
    name: str
    board: str
    mode: str
    code: str
    blocks: List[Dict[str, Any]] = field(default_factory=list)
    hardware: List[Dict[str, Any]] = field(default_factory=list)
    models: List[Dict[str, Any]] = field(default_factory=list)
    profile: Optional[Dict[str, Any]] = None

    @property
    def board_name(self) -> str:
        if self.profile and isinstance(self.profile.get("name"), str):
            return str(self.profile["name"])
        return self.board

    def parts_markdown(self) -> str:
        lines = [f"# {self.name}", "", f"Board: {self.board_name}", ""]
        if not self.hardware:
            lines.append("No parts: the program uses pin blocks only.")
        else:
            lines += ["| Part | Type | Pins |", "| --- | --- | --- |"]
            for p in self.hardware:
                pins = ", ".join(f"{role} {pin}" for role, pin in p.get("pins", {}).items())
                lines.append(f"| {p.get('id', '')} | {p.get('type', '')} | {pins} |")
        for m in self.models:
            counts: Dict[str, int] = {}
            for e in m.get("examples", []):
                counts[e.get("label", "")] = counts.get(e.get("label", ""), 0) + 1
            taught = ", ".join(f"{label}: {counts.get(label, 0)}" for label in m.get("labels", []))
            lines += ["", f"AI model `{m.get('name')}`: inputs {', '.join(m.get('inputs', []))}; examples {taught}"]
        return "\n".join(lines) + "\n"


def _list_of_dicts(value: Any, what: str) -> List[Dict[str, Any]]:
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(v, dict) for v in value):
        raise LaunchpadError(f"{what} must be a list of objects")
    return list(value)


def from_project(project: EoStudioProject) -> LaunchpadProject:
    metadata = project.metadata if isinstance(project.metadata, dict) else {}
    lp = metadata.get("launchpad")
    if not isinstance(lp, dict):
        raise LaunchpadError("this project was not made in the EoStudio Web Launchpad")
    if lp.get("format") != FORMAT_VERSION:
        raise LaunchpadError(f"unsupported launchpad format: {lp.get('format')!r}")
    code = lp.get("code")
    if not isinstance(code, str) or not code.strip():
        raise LaunchpadError("the project has no program")
    if not isinstance(lp.get("board", ""), str) or lp.get("mode", "blocks") not in ("blocks", "code"):
        raise LaunchpadError("the project's board or mode is not valid")
    hardware = _list_of_dicts(project.components, "components")
    for part in hardware:
        pins = part.get("pins", {})
        if (
            not isinstance(part.get("id", ""), str)
            or not isinstance(pins, dict)
            or not all(isinstance(v, str) for v in pins.values())
        ):
            raise LaunchpadError("each component needs an id and a pins object of pin names")
    profile = lp.get("profile")
    if profile is not None and not isinstance(profile, dict):
        raise LaunchpadError("the board profile must be an object")
    return LaunchpadProject(
        name=project.project_name or project.name,
        board=str(lp.get("board", "")),
        mode=str(lp.get("mode", "blocks")),
        code=code,
        blocks=_list_of_dicts(lp.get("blocks"), "blocks"),
        hardware=hardware,
        models=_list_of_dicts(lp.get("models"), "models"),
        profile=profile,
    )


def load_launchpad(path: str) -> LaunchpadProject:
    try:
        project = EoStudioProject.load(path)
    except (OSError, ValueError, TypeError, AttributeError) as exc:
        raise LaunchpadError(f"cannot read {path}: {exc}") from exc
    return from_project(project)


def extract(lp: LaunchpadProject, out_dir: str) -> List[Path]:
    """Write main.py, parts.md and (if any) models.json; return the paths."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    written = [out / "main.py", out / "parts.md"]
    written[0].write_text(lp.code, encoding="utf-8", newline="\n")
    written[1].write_text(lp.parts_markdown(), encoding="utf-8", newline="\n")
    if lp.models:
        p = out / "models.json"
        p.write_text(json.dumps(lp.models, indent=2) + "\n", encoding="utf-8", newline="\n")
        written.append(p)
    return written


# --- Saving to a board -------------------------------------------------------------


class SerialLike(Protocol):
    """The part of ``serial.Serial`` (pyserial) that saving to a board uses."""

    def write(self, data: bytes) -> Any:
        """Send ``data`` to the board."""

    def read(self, size: int = 1) -> bytes:
        """Read up to ``size`` bytes, or fewer when the read times out."""

    def reset_input_buffer(self) -> None:
        """Drop any bytes already received."""


ENTER_RAW = b"\r\x03\x03\x01"
EXEC = b"\x04"
EXIT_RAW = b"\x02"
SOFT_RESET = b"\x04"


def save_main_script(code: str, chunk: int = 512) -> str:
    """A MicroPython program that writes ``code`` to main.py in pieces.

    ``repr`` of a ``str`` is a valid MicroPython string literal, so any text,
    quotes and non-ASCII included, reaches the board unchanged.
    """
    lines = ['f = open("main.py", "w")']
    for i in range(0, len(code), chunk):
        lines.append(f"f.write({code[i : i + chunk]!r})")
    lines.append("f.close()")
    lines.append(f'print("Saved main.py ({len(code)} characters)")')
    return "\n".join(lines) + "\n"


def _read_until(port: SerialLike, marker: bytes, timeout: float) -> bytes:
    buf = b""
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        b = port.read(1)
        if b:
            buf += b
            if buf.endswith(marker):
                return buf
    raise TimeoutError(f"the board did not answer (waiting for {marker!r})")


def save_to_board(port: SerialLike, code: str, *, timeout: float = 5.0, pause: float = 0.01) -> str:
    """Write ``code`` to the board as main.py and soft-reset it to run it.

    Returns what the board printed while saving.
    """
    port.reset_input_buffer()
    port.write(ENTER_RAW)
    _read_until(port, b"raw REPL; CTRL-B to exit\r\n>", timeout)
    data = save_main_script(code).encode("utf-8")
    # The raw REPL reads into a small buffer: send in pieces.
    for i in range(0, len(data), 128):
        port.write(data[i : i + 128])
        time.sleep(pause)
    port.write(EXEC)
    reply = _read_until(port, b"\x04>", timeout)
    if not reply.startswith(b"OK"):
        raise RuntimeError(f"the board refused the program: {reply[:80]!r}")
    out, _, err = reply[2:].partition(b"\x04")
    if err.strip(b"\x04>"):
        raise RuntimeError(err.strip(b"\x04>").decode("utf-8", "replace"))
    port.write(EXIT_RAW + SOFT_RESET)
    return out.decode("utf-8", "replace")
