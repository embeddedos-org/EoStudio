"""CodeQualityChecker.auto_fix() adds key only where it is missing."""

from __future__ import annotations

from eostudio.core.ai.code_quality import CodeQualityChecker


def test_key_after_an_arrow_function_is_seen():
    code = "xs.map((x) => (<li onClick={() => pick(x)} key={x.id}>{x.name}</li>))"
    assert CodeQualityChecker().auto_fix("List.jsx", code) == code


def test_missing_key_is_still_added():
    code = "xs.map((x) => (<li onClick={() => pick(x)}>{x.name}</li>))"
    fixed = CodeQualityChecker().auto_fix("List.jsx", code)
    assert "<li key={x.id} onClick={() => pick(x)}>" in fixed


def test_key_of_a_nested_element_does_not_count():
    code = "xs.map((x) => (<ul className='a'><li key={x.id}>a</li></ul>))"
    assert "<ul key={x.id} className='a'>" in CodeQualityChecker().auto_fix("List.jsx", code)
