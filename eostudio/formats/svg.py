"""SVG format exporter for EoStudio 2D shapes."""

from __future__ import annotations

import os
import re
from html import escape as _html_escape
from typing import Any, Dict, List, Optional

# Code points outside the XML 1.0 ``Char`` production (C0 controls other than
# tab, LF and CR; lone surrogates; U+FFFE and U+FFFF). They have no escaped
# form -- ``&#0;`` is itself ill-formed -- so they are replaced with U+FFFD,
# which keeps the output parseable and leaves the loss visible (#157).
_XML_FORBIDDEN = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ud800-\udfff\ufffe\uffff]")


def _xml_escape(value: Any) -> str:
    """Return ``value`` as text safe for XML content or a quoted attribute."""
    return _html_escape(_XML_FORBIDDEN.sub("\ufffd", str(value)), quote=True)


class SVGExporter:
    """Export 2D shapes to SVG format."""

    def export(
        self,
        shapes: List[Dict[str, Any]],
        width: int = 800,
        height: int = 600,
    ) -> str:
        """Export shapes to an SVG string."""
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{_xml_escape(width)}" height="{_xml_escape(height)}" viewBox="0 0 {_xml_escape(width)} {_xml_escape(height)}">'
        ]
        for shape in shapes:
            shape_type = shape.get("type", "")
            if shape_type == "rect":
                x = shape.get("x", 0)
                y = shape.get("y", 0)
                w = shape.get("width", 100)
                h = shape.get("height", 100)
                fill = shape.get("fill", "none")
                stroke = shape.get("stroke", "black")
                lines.append(
                    f'  <rect x="{_xml_escape(x)}" y="{_xml_escape(y)}" width="{_xml_escape(w)}" height="{_xml_escape(h)}" fill="{_xml_escape(fill)}" stroke="{_xml_escape(stroke)}" />'
                )
            elif shape_type == "circle":
                cx = shape.get("cx", 0)
                cy = shape.get("cy", 0)
                r = shape.get("r", 50)
                fill = shape.get("fill", "none")
                stroke = shape.get("stroke", "black")
                lines.append(
                    f'  <circle cx="{_xml_escape(cx)}" cy="{_xml_escape(cy)}" r="{_xml_escape(r)}" fill="{_xml_escape(fill)}" stroke="{_xml_escape(stroke)}" />'
                )
            elif shape_type == "line":
                x1 = shape.get("x1", 0)
                y1 = shape.get("y1", 0)
                x2 = shape.get("x2", 100)
                y2 = shape.get("y2", 100)
                stroke = shape.get("stroke", "black")
                lines.append(
                    f'  <line x1="{_xml_escape(x1)}" y1="{_xml_escape(y1)}" x2="{_xml_escape(x2)}" y2="{_xml_escape(y2)}" stroke="{_xml_escape(stroke)}" />'
                )
            elif shape_type == "text":
                x = shape.get("x", 0)
                y = shape.get("y", 0)
                content = shape.get("content", "")
                fill = shape.get("fill", "black")
                lines.append(
                    f'  <text x="{_xml_escape(x)}" y="{_xml_escape(y)}" fill="{_xml_escape(fill)}">{_xml_escape(content)}</text>'
                )
        lines.append("</svg>")
        return "\n".join(lines)

    def export_to_file(
        self,
        shapes: List[Dict[str, Any]],
        filepath: str,
        width: int = 800,
        height: int = 600,
    ) -> None:
        """Export shapes to an SVG file."""
        os.makedirs(os.path.dirname(filepath) or ".", exist_ok=True)
        content = self.export(shapes, width=width, height=height)
        with open(filepath, "w", encoding="utf-8") as fh:
            fh.write(content)


def export_svg(
    shapes: List[Dict[str, Any]],
    filepath: str,
    width: int = 800,
    height: int = 600,
) -> None:
    """Write ``shapes`` to ``filepath`` as SVG.

    The function form `eostudio.formats.project` imports; the argument order
    matches `export_obj` and `export_stl_ascii`, destination second.

    Args:
        shapes: Shape dictionaries, as stored on a scene's ``objects``.
        filepath: Destination ``.svg`` file path.
        width: Viewport width in user units.
        height: Viewport height in user units.
    """
    SVGExporter().export_to_file(shapes, filepath, width=width, height=height)
