import ast
import shutil
import subprocess
from types import SimpleNamespace

import pytest

pytest.importorskip("tkinter", reason="the UML editor needs tkinter")

from eostudio.gui.editors.uml_editor import UMLEditor  # noqa: E402

NEW_CLASS = {
    "type": "class",
    "name": "MyClass",
    "attributes": ["+name: String", "+id: int"],
    "methods": ["+toString(): String"],
}
STORE = {
    "type": "class",
    "name": "Store",
    "attributes": ["-count: int = 0", "~tag", "# open : Boolean = true"],
    "methods": ["+find(id: int, names: Map<String, int>): boolean", "~close()", "-load(path: String = x): void"],
}


def _generate(language, element):
    # _gen_code() reads nothing but the diagram, so no window is needed.
    return UMLEditor._gen_code(SimpleNamespace(_elements={"Class": [element]}), language)


@pytest.mark.parametrize(
    "language, attributes, methods",
    [
        (
            "Java",
            ["private int count;", "private String tag;", "private boolean open;"],
            [
                "public boolean find(int id, Map<String, int> names) {",
                "public void close() {",
                "public void load(String path) {",
            ],
        ),
        (
            "Kotlin",
            ["var count: Int? = null", "var tag: String? = null", "var open: Boolean? = null"],
            ["fun find(id: Int, names: Map<String, int>): Boolean {", "fun close() {", "fun load(path: String) {"],
        ),
        (
            "TypeScript",
            ["count: number;", "tag: string;", "open: boolean;"],
            [
                "find(id: number, names: Map<String, int>): boolean {",
                "close(): void {",
                "load(path: string): void {",
            ],
        ),
        (
            "C++",
            ["int count;", "std::string tag;", "bool open;"],
            ["bool find(int id, Map<String, int> names);", "void close();", "void load(std::string path);"],
        ),
        (
            "C#",
            ["public int count { get; set; }", "public string tag { get; set; }", "public bool open { get; set; }"],
            [
                "public bool find(int id, Map<String, int> names) {",
                "public void close() {",
                "public void load(string path) {",
            ],
        ),
    ],
)
def test_members_follow_the_declaration(language, attributes, methods):
    lines = [line.strip() for line in _generate(language, STORE).split("\n")]
    for declaration in attributes + methods:
        assert declaration in lines


def test_python_members():
    tree = ast.parse(_generate("Python", STORE))
    functions = {f.name: [a.arg for a in f.args.args] for f in tree.body[0].body}
    assert functions == {
        "__init__": ["self"],
        "find": ["self", "id", "names"],
        "close": ["self"],
        "load": ["self", "path"],
    }
    assert "self.tag = None" in _generate("Python", STORE)


def test_a_new_class_keeps_the_return_type_of_its_method():
    assert "    public String toString() {\n        throw " in _generate("Java", NEW_CLASS)
    assert "    override fun toString(): String {\n" in _generate("Kotlin", NEW_CLASS)


@pytest.mark.skipif(not shutil.which("g++"), reason="needs a C++ compiler")
def test_a_new_class_is_valid_cpp(tmp_path):
    source = tmp_path / "model.cpp"
    source.write_text(_generate("C++", NEW_CLASS), encoding="utf-8")
    result = subprocess.run(["g++", "-fsyntax-only", str(source)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
