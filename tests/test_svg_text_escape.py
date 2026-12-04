"""Regression: SVG exporter must escape XML special characters in text content.

Text shapes whose content contains &, < or > produce malformed SVG that
cannot be parsed as valid XML.
"""
import unittest
import xml.etree.ElementTree as ET

from eostudio.formats.svg import SVGExporter


class TestSVGTextEscape(unittest.TestCase):
    def test_ampersand_in_text_produces_valid_svg(self):
        shapes = [{"type": "text", "x": 10, "y": 20, "content": "A & B"}]
        svg = SVGExporter().export(shapes)
        root = ET.fromstring(svg)
        texts = root.findall(".//{http://www.w3.org/2000/svg}text")
        self.assertEqual(len(texts), 1)
        self.assertEqual(texts[0].text, "A & B")

    def test_angle_brackets_in_text(self):
        shapes = [{"type": "text", "x": 0, "y": 0, "content": "x < y > z"}]
        svg = SVGExporter().export(shapes)
        root = ET.fromstring(svg)
        texts = root.findall(".//{http://www.w3.org/2000/svg}text")
        self.assertEqual(texts[0].text, "x < y > z")

    def test_normal_text_still_works(self):
        shapes = [{"type": "text", "x": 5, "y": 5, "content": "Hello World"}]
        svg = SVGExporter().export(shapes)
        root = ET.fromstring(svg)
        texts = root.findall(".//{http://www.w3.org/2000/svg}text")
        self.assertEqual(texts[0].text, "Hello World")


if __name__ == "__main__":
    unittest.main()
