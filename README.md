# EoStudio

[![CI](https://github.com/embeddedos-org/EoStudio/actions/workflows/ci.yml/badge.svg)](https://github.com/embeddedos-org/EoStudio/actions/workflows/ci.yml)
[![CodeQL](https://github.com/embeddedos-org/EoStudio/actions/workflows/codeql.yml/badge.svg)](https://github.com/embeddedos-org/EoStudio/actions/workflows/codeql.yml)
[![Scorecard](https://github.com/embeddedos-org/EoStudio/actions/workflows/scorecard.yml/badge.svg)](https://github.com/embeddedos-org/EoStudio/actions/workflows/scorecard.yml)
[![Release](https://github.com/embeddedos-org/EoStudio/actions/workflows/release.yml/badge.svg)](https://github.com/embeddedos-org/EoStudio/actions/workflows/release.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

EoStudio is a Python IDE and design tool for the
[EmbeddedOS (EoS)](https://github.com/embeddedos-org) ecosystem. It has a
Tkinter desktop GUI with visual editors (UI, 3D, CAD, game, hardware, UML,
database and others), code generators for many targets, 2D/3D file export,
optional AI-assisted coding, and a plugin system. The command-line entry
point is `EoStudio` (built on `click`); many of its commands are not working
yet (see [Status](#status)). Package version: 3.1.0 (`pyproject.toml`).

## Status

**Experimental.** The library code under `eostudio/` is broad and has a large
unit test suite (see [Test](#test)), but not every part is finished:

- Many CLI commands do not work yet:
  - These are wired to modules or classes that are not in the repository, so
    they fail with `ModuleNotFoundError` or `ImportError`: `export`,
    `codegen`, `new`, `ide`, `uml-codegen`, `simulate`, `dbgen`, `teach`,
    `react-motion`, `generate-ui`, `design-system`, `screenshot-to-ui`,
    `promo`, `prototype`, `palette`, `spec` and `ui-kit`.
  - These call library methods or arguments that do not match the current
    code, so they fail with `AttributeError` or `TypeError`: `ask`, `ai`
    (every `--action`), `build`, `lint`, `init`, `config`, `scaffold`,
    `deploy`, `db`, `remote`, `profile`, `api`, `collab` and `security`.

  The library modules behind them (for example the code generators in
  `eostudio/codegen/`, the exporters in `eostudio/formats/` and the build
  system code in `eostudio/core/devtools/`) exist and are covered by the unit
  tests, and can be used from Python.
- The GUI needs Tkinter and a display. GUI modules are skipped by the test
  suite when Tkinter is not available.
- AI features need an optional extra and a model backend (OpenAI, Anthropic
  or a local Ollama server). They do nothing useful without one.
- Some documents under `docs/` and `examples/` were written for older
  versions and may not match the current code (for example, `examples/`
  contains only a README, not the example projects it lists).

## What it does

- **Visual editors** (`eostudio/gui/editors/`): UI designer, 3D modeler, CAD,
  image editor, game editor, product designer, interior designer, UML,
  simulation, database, hardware, promo and a code editor. `EoStudio launch`
  starts the GUI on the 3D modeler; `--editor <name>` starts it on another
  editor (every editor except hardware has a `--editor` value; the image
  editor is `paint`).
- **Code generation** (`eostudio/codegen/`): React (including animated
  components), Flutter, HTML/CSS, web app, WASM, GTK, .NET, desktop, mobile,
  Compose, game engine, database schemas, hardware, OpenSCAD and device tree,
  plus a UI component kit.
- **2D/3D formats** (`eostudio/formats/`): SVG, DXF, STL, OBJ and glTF, plus
  the EoStudio project format.
- **Developer tools** (`eostudio/core/devtools/`, `eostudio/core/ide/`): build
  system detection, test runner, Git integration (including blame and
  smart diff), REST API client, database client, Docker, CI/CD, remote SSH,
  profiling and live preview.
- **ebuild front end**: the build system code sends projects with a
  `build.yaml` to the real `ebuild` CLI (see below).
- **AI assistance** (`eostudio/core/ai/`, optional): multi-model router,
  inline completion, agentic coder, chat, code review, test and doc generation,
  workspace intelligence and voice-to-code.
- **Collaboration** (`eostudio/core/collaboration/`): real-time multi-user
  editing (Operational Transformation and CRDT code), presence and comments.
- **Security checks** (`eostudio/core/security/`,
  `eostudio/core/devtools/security.py`): static analysis, dependency and
  secret scanning helpers. The `EoStudio security` command does not work yet
  (see [Status](#status)).
- **Plugins** (`eostudio/plugins/`): plugin base class and marketplace, with
  bundled plugins for [eOffice](https://github.com/embeddedos-org/eOffice) and
  [EoSim](https://github.com/embeddedos-org/EoSim).
- **Release videos** (`eostudio/core/video/`): `EoStudio release-video` builds
  a release video from the git changelog. Rendering needs Manim and ffmpeg;
  narration needs the `video` extra. See
  [`docs/release-video-guide.md`](docs/release-video-guide.md).

## Where it fits in EoS

EoStudio is developer tooling for EoS. It hands builds to
[ebuild](https://github.com/embeddedos-org/ebuild) and connects to
[EoSim](https://github.com/embeddedos-org/EoSim) and
[eOffice](https://github.com/embeddedos-org/eOffice) through bundled plugins.

## Building EmbeddedOS projects

EoStudio is a front end for [ebuild](https://github.com/embeddedos-org/ebuild),
the platform's build control plane. It drives ebuild rather than reimplementing
what ebuild does (`eostudio/core/devtools/ebuild_backend.py`).

A project containing a `build.yaml` is recognised as an ebuild project and built
through the real CLI:

| Action | Command |
|---|---|
| Build | `ebuild build` |
| Test | `ebuild test` |
| Clean | `ebuild clean` |
| Run | `ebuild monitor` |

The board is selected separately, by `ebuild configure --board <board>`; there
is no top-level `--platform` or `--config` flag. A config or flag that cannot be
translated into a real ebuild command raises an error instead of being guessed.

`build.yaml` is matched ahead of every other marker on purpose. ebuild generates
its build files into the build directory, so a project that has been configured
once carries a `CMakeLists.txt` as well; matching CMake first would hand the
project to a backend that bypasses the toolchain that owns it.

The generic backends (npm, Cargo, Gradle and the rest) remain available for
ordinary projects opened in the IDE. They are not used for EmbeddedOS targets.
The `ebuild` executable itself is not bundled; it must be installed separately.

This routing lives in `BuildSystemManager`
(`eostudio/core/devtools/build_system.py`) and is covered by
`tests/unit/test_ebuild_backend.py`. The `EoStudio build` command does not
reach it yet (see [Status](#status)); from Python,
`BuildSystemManager("path/to/project").build()` does.

## Install

Requires Python 3.10 or newer. The GUI also needs Tkinter (bundled with the
python.org installers; on Debian/Ubuntu it is the `python3-tk` package).

```bash
git clone https://github.com/embeddedos-org/EoStudio.git
cd EoStudio
pip install -e ".[dev]"
EoStudio --help
```

The base install pulls `click` and `requests`. AI and integration features are
opt-in extras:

| Extra | Adds |
|---|---|
| `.[dev]` | `pytest`, `pytest-cov`, `flake8`, `mypy` |
| `.[ai]` | OpenAI model backend (`httpx`, `tiktoken`, `openai`) |
| `.[ai-full]` | `ai` plus `anthropic` |
| `.[ai-local]` | Local/Ollama backend via `httpx` |
| `.[database]` | PostgreSQL, MySQL, MongoDB, Redis clients |
| `.[cloud]` | `httpx`, `keyring` |
| `.[video]` | `edge-tts` (narrated release videos) |
| `.[all]` | `ai`, `database`, `cloud` and `video` plus `Pillow`, `pyyaml`, `websockets`, `watchdog`, `rich` (not `anthropic`) |

## Quick start

```bash
EoStudio --help                    # list all commands
EoStudio launch --editor ui        # open the UI designer (needs Tkinter + display)
EoStudio launch --editor 3d        # 3D modeler; see --help for the full list
EoStudio test                      # run tests with the detected framework
```

Code generators and exporters can be used directly from Python (for example
`from eostudio.codegen.react import ReactGenerator` or
`from eostudio.formats.stl import STLExporter`). See
[`docs/codegen-guide.md`](docs/codegen-guide.md) and
[`docs/api-reference.md`](docs/api-reference.md); the CLI examples in those
guides use commands listed as not working under [Status](#status).

## Test

```bash
pip install -e ".[dev]"
pytest        # runs tests/ (configured in pyproject.toml)
```

Last local run (macOS, Python 3.12, no Tkinter): 1318 passed, 27 skipped
(GUI modules without a display), 1 xfailed. Tests live in `tests/unit/`,
`tests/integration/`, `tests/functional/` and `tests/simulation/`.

## Repository layout

| Path | Contents |
|---|---|
| `eostudio/cli/` | The `EoStudio` command-line interface |
| `eostudio/core/ai/` | Model router, orchestrator, inline completion, agentic coder, chat, review |
| `eostudio/core/collaboration/` | Real-time multi-user editing, presence, comments |
| `eostudio/core/ide/` | Code intelligence, Git integration, smart diff, terminal, debugger |
| `eostudio/core/devtools/` | Build systems, ebuild backend, test runner, API/DB clients, Docker, CI/CD |
| `eostudio/core/security/` | Static analysis and secret scanning |
| `eostudio/core/` (more) | `ui`, `ui_flow`, `animation`, `geometry`, `prototyping`, `scaffold`, `simulation`, `deploy`, `specs`, `uml`, `video`, `enterprise` |
| `eostudio/codegen/` | Code generators (see [What it does](#what-it-does)) |
| `eostudio/formats/` | SVG, DXF, STL, OBJ, glTF and project format |
| `eostudio/gui/` | Tkinter desktop GUI (`app`, `editors`, `widgets`, `dialogs`) |
| `eostudio/platform/` | Display backends: Tkinter, web, PWA, Electron, macOS, EoS |
| `eostudio/plugins/` | Plugin base, marketplace, `eoffice` and `eosim` plugins |
| `eostudio/templates/` | Project and sample templates |
| `tests/` | pytest suite |
| `docs/` | Guides, book sources, Wiki snapshot, product page (`docs/site/`); the MkDocs config is `mkdocs.yml` at the root |
| `enterprise/` | Docker and Helm deployment files and a deployment guide |
| `skills/` | Agent skill definitions (create template, ebuild, KiCad) |
| `promo/` | Scripts and assets for promotional videos |

## Documentation

- [Getting started](docs/getting-started.md)
- [Architecture](docs/architecture.md)
- [Editors guide](docs/editors-guide.md)
- [Code generation guide](docs/codegen-guide.md)
- [AI guide](docs/ai-guide.md)
- [Plugin guide](docs/plugin-guide.md)
- [Integration guide](docs/integration-guide.md)
- [API reference](docs/api-reference.md)
- [Testing standards](TESTING.md)
- [Changelog](CHANGELOG.md)

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) and the
[Code of Conduct](CODE_OF_CONDUCT.md). Report security issues as described in
[SECURITY.md](SECURITY.md).

## License

Licensed under the [MIT License](LICENSE).
Copyright (c) 2024-2026 EmbeddedOS (EoS) Research Foundation.
