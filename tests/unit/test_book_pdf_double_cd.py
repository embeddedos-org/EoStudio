"""The book workflow enters docs/book once before it runs pandoc."""

import re
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "book-build.yml"


def test_generate_pdf_changes_directory_once():
    text = WORKFLOW.read_text(encoding="utf-8")
    step = text.split("- name: Generate PDF", 1)[1].split("- name:", 1)[0]
    # Each step starts in the repository root, so a second relative cd fails.
    assert re.findall(r"^\s*cd (\S+)$", step, re.M) == ["docs/book"]
