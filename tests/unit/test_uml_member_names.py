"""UMLCodeGen accepts members written in UML notation."""

from __future__ import annotations

import ast

import pytest

from eostudio.core.uml import ClassDiagram, UMLClass, UMLCodeGen


def _diagram(attributes, methods):
    return ClassDiagram("people", classes=[UMLClass("Person", attributes, methods)])


UML = _diagram(["+name: String", "- id : int = 0", "#tags", "~zip"], ["+toString(): String", "-load(path: String)"])
PLAIN = _diagram(["name", "id", "tags", "zip"], ["toString", "load"])
LANGUAGES = ["python", "java", "kotlin", "typescript", "cpp", "csharp"]


@pytest.mark.parametrize("language", LANGUAGES)
def test_uml_notation_gives_the_same_code_as_bare_names(language):
    generate = getattr(UMLCodeGen, f"generate_{language}")
    assert generate(UML) == generate(PLAIN)


def test_python_output_parses():
    cls = ast.parse(UMLCodeGen.generate_python(UML)).body[1]
    fields = [n.targets[0].id for n in cls.body if isinstance(n, ast.Assign)]
    methods = [n.name for n in cls.body if isinstance(n, ast.FunctionDef)]
    assert (fields, methods) == (["name", "id", "tags", "zip"], ["toString", "load"])


def test_bare_names_are_written_as_before():
    assert "    private Object name;\n" in UMLCodeGen.generate_java(PLAIN)
    assert "    public void toString() { }\n" in UMLCodeGen.generate_java(PLAIN)
