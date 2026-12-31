"""The workspace dependency graph follows imports to the files they name."""

import os

from eostudio.core.ai.workspace_intelligence import WorkspaceIntelligence


def _analyze(tmp_path, files):
    root = tmp_path / "repos"  # contains "os" and "re", like many real paths
    for name, content in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    wi = WorkspaceIntelligence(str(root))
    wi.index()

    def rel(path):
        return os.path.relpath(path, wi.workspace).replace(os.sep, "/")

    graph = {rel(k): [rel(d) for d in v] for k, v in wi._index.dependency_graph().items()}
    return graph, [(rel(a), rel(b)) for a, b in wi.analyze_health().circular_deps]


def test_python_imports(tmp_path):
    graph, circular = _analyze(
        tmp_path,
        {
            "pkg/__init__.py": "",
            "pkg/a.py": "import os\nimport re\nfrom pkg.b import x\n",
            "pkg/b.py": "from .sub.c import y\nx = 1\n",
            "pkg/json.py": "",
            "pkg/sub/__init__.py": "",
            "pkg/sub/c.py": "import json\nfrom ..d import z\ny = 1\n",
            "pkg/d.py": "z = 1\n",
        },
    )
    assert graph["pkg/a.py"] == ["pkg/b.py"]
    assert graph["pkg/b.py"] == ["pkg/sub/c.py"]
    assert graph["pkg/sub/c.py"] == ["pkg/d.py"]  # stdlib json, not pkg/json.py
    assert circular == []


def test_real_python_cycle_is_reported(tmp_path):
    _, circular = _analyze(
        tmp_path,
        {"pkg/__init__.py": "", "pkg/a.py": "import pkg.b\n", "pkg/b.py": "from .a import x\n"},
    )
    assert [set(pair) for pair in circular] == [{"pkg/a.py", "pkg/b.py"}]


def test_typescript_imports(tmp_path):
    graph, circular = _analyze(
        tmp_path,
        {
            "src/App.tsx": "import React from 'react';\nimport { B } from './components/Button';\n",
            "src/components/Button.tsx": "import { u } from '../utils';\nimport { t } from '../types.js';\n",
            "src/utils/index.ts": "export const u = 1;\n",
            "src/types.ts": "export const t = 1;\n",
            "src/react-helpers.ts": "export const h = 1;\n",
        },
    )
    assert graph["src/App.tsx"] == ["src/components/Button.tsx"]
    assert graph["src/components/Button.tsx"] == ["src/utils/index.ts", "src/types.ts"]
    assert circular == []
