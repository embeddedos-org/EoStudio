"""generate_java() returns one source file, which may hold one public class at most."""

from __future__ import annotations

import re

from eostudio.core.uml import ClassDiagram, UMLClass, UMLCodeGen


def _classes(*names):
    java = UMLCodeGen.generate_java(ClassDiagram("shop", classes=[UMLClass(n) for n in names]))
    return re.findall(r"^(public )?class (\w+) \{$", java, re.M)


def test_several_classes_are_not_public():
    assert _classes("Order", "Customer") == [("", "Order"), ("", "Customer")]


def test_a_single_class_stays_public():
    assert _classes("Order") == [("public ", "Order")]
