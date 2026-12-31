"""The generated Jest config loads a setup file, and that file is generated too."""

import re

from eostudio.core.ai.test_agent import AITestAgent


def test_jest_setup_file_is_configured_and_written(tmp_path):
    configs = AITestAgent(test_framework="jest").generate_test_config(str(tmp_path))
    match = re.search(r'setupFilesAfterEnv: \["<rootDir>/([^"]+)"\]', configs["jest.config.ts"])
    assert match, configs["jest.config.ts"]
    assert "@testing-library/jest-dom" in (tmp_path / match.group(1)).read_text()
