"""Each input in a generated React screen needs its own valid state variable."""

import re

from eostudio.codegen.react import ReactGenerator


def _screen(components):
    return ReactGenerator().generate(components, [])["src/screens/Home.jsx"]


def _state(source):
    return re.findall(r"const \[(\w+), (\w+)\] = useState", source)


def test_inputs_with_the_same_label_do_not_share_or_redeclare_state():
    source = _screen(
        [
            {"type": "Input", "label": "Name"},
            {"type": "Card", "children": [{"type": "Input", "label": "Name"}, {"type": "TextArea", "label": "Name"}]},
        ]
    )

    assert _state(source) == [("name", "setName"), ("name2", "setName2"), ("name3", "setName3")]
    assert re.findall(r"value=\{(\w+)\}", source) == ["name", "name2", "name3"]
    assert re.findall(r"=> (set\w+)\(", source) == ["setName", "setName2", "setName3"]


def test_unlabelled_inputs_do_not_redeclare_state():
    source = _screen([{"type": "Input"}, {"type": "Input"}])

    assert [name for name, _ in _state(source)] == ["field", "field2"]


def test_reserved_words_and_leading_digits_are_not_used_as_names():
    source = _screen([{"type": "Input", "label": text} for text in ("Class", "Styles", "2nd address")])

    assert [name for name, _ in _state(source)] == ["classValue", "stylesValue", "field2ndAddress"]


def test_ordinary_labels_keep_their_names():
    source = _screen([{"type": "Input", "label": "Email"}, {"type": "TextArea", "label": "About you"}])

    assert _state(source) == [("email", "setEmail"), ("aboutYou", "setAboutYou")]
