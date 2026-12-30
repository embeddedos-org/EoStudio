"""Text from a design must not change the markup of the React, Vue, Svelte, Angular and Next.js exports."""

import html
import re

import pytest

from eostudio.codegen.react import ReactGenerator
from eostudio.codegen.react_motion import ReactMotionGenerator
from eostudio.codegen.webapp import WebAppGenerator
from eostudio.core.animation.timeline import AnimationTimeline

TEXT = 'Save <draft> & "{user}"'
COMPONENTS = [
    {"type": "Button", "label": TEXT},
    {"type": "Text", "label": TEXT},
    {"type": "Input", "label": "Name", "placeholder": TEXT},
    {"type": "Image", "label": TEXT, "alt": TEXT, "src": "/img?a=1&b=2"},
]
MORE = [
    {"type": "List", "items": [TEXT]},
    {"type": "AppBar", "title": TEXT},
    {"type": "BottomNav", "items": [TEXT]},
    {"type": "TabBar", "tabs": [TEXT]},
]


def _exports():
    screens = [{"name": "Home", "components": COMPONENTS}]
    yield "react", ReactGenerator().generate([], screens)
    yield "gsap", ReactMotionGenerator("gsap").generate(AnimationTimeline(), [], screens)
    yield "framer-motion", ReactMotionGenerator().generate(AnimationTimeline(), [], screens)
    screens = [{"name": "Home", "components": COMPONENTS + MORE}]
    for frontend in sorted(WebAppGenerator.SUPPORTED_FRONTENDS):
        files = WebAppGenerator(frontend).generate(screens, TEXT)
        yield "webapp-" + frontend, {path: text for path, text in files.items() if path.startswith("frontend/")}


@pytest.mark.parametrize("files", [pytest.param(files, id=name) for name, files in _exports()])
def test_text_is_escaped_everywhere_and_reads_back_unchanged(files):
    markup = "\n".join(
        text for path, text in files.items() if path.endswith((".jsx", ".tsx", ".vue", ".svelte", ".ts"))
    )

    markup = re.sub(r'^  title: ".*",$', "", markup, flags=re.M)  # a JavaScript string, tested below

    assert "<draft>" not in markup
    assert "{user}" not in markup
    shown = [html.unescape(text) for text in re.findall(r">([^<>{}\n]*draft[^<>{}\n]*)</", markup)]
    assert len(shown) >= 2
    assert set(shown) == {TEXT}


def test_screen_names_are_escaped_in_links_and_headings():
    screens = [{"name": "Q&A", "components": []}]

    assert '<Link to="/">Q&amp;A</Link>' in ReactGenerator().generate([], screens)["src/App.jsx"]
    files = WebAppGenerator("react").generate(screens, "Shop")
    assert '<Link to="/">Q&amp;A</Link>' in files["frontend/src/App.tsx"]
    assert any("<h1>Q&amp;A</h1>" in text for text in files.values())


def test_react_attributes():
    source = ReactGenerator().generate(COMPONENTS, [])["src/screens/Home.jsx"]
    escaped = "Save &lt;draft&gt; &amp; &quot;&#123;user&#125;&quot;"

    assert f'placeholder="{escaped}"' in source
    assert f'<img src="/img?a=1&amp;b=2" alt="{escaped}"' in source


def test_input_state_is_still_named_after_the_plain_label():
    components = [{"type": "Input", "label": "Q & A"}]
    screens = [{"name": "Home", "components": components}]

    react = WebAppGenerator("react").generate(screens, "Shop")["frontend/src/screens/HomeScreen.tsx"]
    vue = WebAppGenerator("vue").generate(screens, "Shop")["frontend/src/screens/HomeScreen.vue"]

    assert "const [qA, setQA] = useState('');" in react
    assert "value={qA}" in react
    assert 'v-model="qA"' in vue
    assert "const qA = ref('');" in vue


def test_next_title_is_a_valid_string():
    layout = WebAppGenerator("nextjs").generate([], 'Bob\'s "Shop"')["frontend/src/app/layout.tsx"]

    assert '  title: "Bob\'s \\"Shop\\"",\n' in layout


def test_plain_text_and_apostrophes_are_unchanged():
    source = ReactGenerator().generate([{"type": "Text", "label": "Don't panic: 100% (ok)"}], [])

    assert "<p>Don't panic: 100% (ok)</p>" in source["src/screens/Home.jsx"]
