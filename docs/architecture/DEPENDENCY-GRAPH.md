# EoStudio: Dependency graph

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Build and runtime dependencies

All Python dependencies are declared in [`pyproject.toml`](../../pyproject.toml) as lower bounds (`>=`). The repository has no lock file and no `requirements.txt`, so no exact version is pinned anywhere in the repository.

| Dependency | Kind | Version constraint | Where declared |
| --- | --- | --- | --- |
| Python | Interpreter | `>=3.10`; CI tests 3.10, 3.11, 3.12 | `pyproject.toml` `requires-python`; [`ci.yml`](../../.github/workflows/ci.yml) matrix |
| setuptools, wheel | Build backend | `setuptools>=68.0`, `wheel` unconstrained | `pyproject.toml` `[build-system]` |
| click | Runtime (base) | `>=8.1` | `pyproject.toml` `dependencies` |
| requests | Runtime (base) | `>=2.31` | `pyproject.toml` `dependencies` |
| pytest, pytest-cov, flake8, mypy | Extra `dev` | `>=7.0`, `>=4.0`, `>=6.0`, `>=1.0` | `pyproject.toml` |
| httpx, tiktoken, openai | Extra `ai` | `>=0.25`, `>=0.5`, `>=1.30` | `pyproject.toml` |
| anthropic | Extra `ai-full` | `>=0.25` | `pyproject.toml` |
| psycopg2-binary, pymysql, pymongo, redis | Extra `database` | `>=2.9`, `>=1.1`, `>=4.5`, `>=5.0` | `pyproject.toml` |
| httpx, keyring | Extra `cloud` | `>=0.25`, `>=24.0` | `pyproject.toml` |
| edge-tts | Extra `video` | `>=6.1` | `pyproject.toml` |
| Pillow, pyyaml, websockets, watchdog, rich | Extra `all` only | `>=10.0`, `>=6.0`, `>=12.0`, `>=4.0`, `>=13.0` | `pyproject.toml` |
| Tkinter | System library for the GUI | Not constrained | [`README.md`](../../README.md) "Install" |
| ebuild executable | External tool, called as a process | Not declared; not bundled | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py), [`README.md`](../../README.md) |
| Native build tools (npm, yarn, pnpm, pip, poetry, uv, cargo, go, gradle, maven, cmake, make, dotnet, swift, buck, bazel) | External tools, called as processes | Not declared | [`build_system.py`](../../eostudio/core/devtools/build_system.py) |
| Manim, ffmpeg | External tools for release videos | Not declared in `pyproject.toml` | [`docs/release-video-guide.md`](../release-video-guide.md) |
| Container base images | `python:3.11-slim` with apt packages `git`, `curl`, `ffmpeg` (unversioned); `ollama/ollama:latest` (compose profile `offline`); `python:3.12-slim` for the enterprise image; Helm image `embeddedos/eostudio:enterprise-latest` | Tags, not digests | [`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml), [`enterprise/docker/Dockerfile`](../../enterprise/docker/Dockerfile), [`enterprise/helm/values.yaml`](../../enterprise/helm/values.yaml) |
| Language servers and debug adapters (`pyright-langserver`, `pylsp`, `typescript-language-server`, `clangd`, `debugpy`, `js-debug-adapter`) | External tools for the IDE services | Not declared | [`language_server.py`](../../eostudio/core/ide/language_server.py), [`debugger.py`](../../eostudio/core/ide/debugger.py) |
| `git`, Docker, `kubectl` | External tools for Git integration, the coding agent's commits, containers and Kubernetes | Not declared | [`git_integration.py`](../../eostudio/core/ide/git_integration.py), [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py), [`containers.py`](../../eostudio/core/devtools/containers.py) |
| Electron executable | External tool for `ElectronBackend` | Not declared | [`electron_backend.py`](../../eostudio/platform/electron_backend.py) |
| `libeos_display` shared library | Native library from an eos build, loaded with `ctypes` | Not declared; searched through `EOS_LIB_PATH`, a sibling `eos/build` directory and system paths | [`eos_display.py`](../../eostudio/platform/eos_display.py) |
| OpenOCD | Named in generated firmware build files only; EoStudio does not run it | Not applicable | `generate_openocd_cfg` in [`codegen/hardware.py`](../../eostudio/codegen/hardware.py) |

CI tool dependencies (from [`.github/workflows/`](../../.github/workflows/)):

| Dependency | Reference | Where |
| --- | --- | --- |
| `actions/checkout`, `actions/setup-python`, `actions/upload-artifact`, `actions/download-artifact` | `@v4`, `@v5`, `@v4`, `@v4` (14, 8, 4 and 2 uses) | `ci.yml` and others |
| `actions/configure-pages`, `actions/upload-pages-artifact`, `actions/deploy-pages` | `@v4`, `@v3`, `@v4` | [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) |
| `actions/github-script` | `@v7` | [`auto-assign.yml`](../../.github/workflows/auto-assign.yml) |
| `softprops/action-gh-release` | `@v2` (3 uses) | [`book-build.yml`](../../.github/workflows/book-build.yml), [`video-build.yml`](../../.github/workflows/video-build.yml) |
| pandoc | `3.6.1` (`PANDOC_VERSION`), downloaded as a `.deb`; Eisvogel template | [`book-build.yml`](../../.github/workflows/book-build.yml) |
| Manim, edge-tts, mutagen | `manim==0.18.1` in `video-build.yml`; unversioned in `release-video.yml` | [`video-build.yml`](../../.github/workflows/video-build.yml), [`release-video.yml`](../../.github/workflows/release-video.yml) |
| `github/codeql-action` | `@v3` | [`codeql.yml`](../../.github/workflows/codeql.yml), [`scorecard.yml`](../../.github/workflows/scorecard.yml) |
| `ossf/scorecard-action` | `@v2.4.3` | `scorecard.yml` |
| `embeddedos-org/.github` `linked-issue-policy.yml` | Full commit SHA `9c70a24…` | [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) |
| `embeddedos-org/ebuild` `_reusable-orchestrator.yml` | `@v1` | [`release.yml`](../../.github/workflows/release.yml) |
| ruff, mypy, pip-audit, bandit | Installed by `pip install` in the job, no version given | `ci.yml` |

## Organisation repositories consumed and consuming

| Repository | Direction | How | Evidence |
| --- | --- | --- | --- |
| ebuild | Consumed at run time | `ebuild` CLI as a subprocess for `build.yaml` projects (EC05 consumer) | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) |
| ebuild | Consumed in CI | Release orchestration reusable workflow `@v1`; listed as an exception in the organisation workflow allowlist, but absent at that ref (GitHub API 404, 2026-12-15) | [`release.yml`](../../.github/workflows/release.yml) |
| EoSim | Consumed, optional | `importlib.import_module("eosim")`; bridge is a stub | [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py), [`eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py) |
| eOffice | Consumed, optional | HTTP client to the eOffice backend, default `http://localhost:3001` | [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py) |
| `.github` | Consumed in CI | Linked-issue policy reusable workflow | [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) |
| eos | Consumed, optional and unplaced | `libeos_display` through `ctypes` for the EoS display backend (conflicts with ADR-201 decision 3; gap) | [`eos_display.py`](../../eostudio/platform/eos_display.py) |
| ePhysicalAI-PCB-Hardware-Designs | Target only | Drafts handed to the hardware validation workspace (EI07, EI25) | — |
| ebuild; `www.embeddedos.org` Web Lab | Target consumers of EC13 | Contract index EC13 (Web Lab proposed, OD-3) | — |
| embeddedos-stack | Target consumer | `developer-stack` profile lists ebuild, EoStudio and EoSim as engineering dependencies (organisation architecture.md; OD-8) | — |
| embeddedos-org.github.io, `www.embeddedos.org`, eBooks | Target co-owners of EI11b | Pilot publishing at G6 | — |

## Dependency diagram

Current state. Dashed edges are optional.

```mermaid
graph LR
  eostudio["EoStudio 3.1.0"]
  eostudio --> click["click >=8.1"]
  eostudio --> requests["requests >=2.31"]
  eostudio -.->|"extras"| extras["ai, ai-full, ai-local, database, cloud, video, all"]
  eostudio -.->|"GUI"| tk["Tkinter"]
  eostudio -->|"subprocess"| ebuild["ebuild CLI (not declared)"]
  eostudio -->|"subprocess"| native["native build tools"]
  eostudio -.->|"import"| eosim["eosim package"]
  eostudio -.->|"HTTP"| eoffice["eOffice backend"]
  eostudio -.->|"ctypes (unplaced)"| eoslib["eos libeos_display"]
  eostudio -->|"subprocess"| idetools["language servers, debug adapters, git"]
  ci["EoStudio workflows"] -->|"@v1"| orch["ebuild _reusable-orchestrator.yml"]
  ci -->|"commit SHA"| lip[".github linked-issue-policy.yml"]
  weblab["Web Lab (proposed)"] -.->|"EC13 target"| eostudio
  stack["embeddedos-stack developer-stack (OD-8)"] -.->|"engineering dependency"| eostudio
```

Vendored or third-party code tracked in the repository: none. The KiCad skill script ([`sch_inventory.py`](../../skills/eostudio-kicad/scripts/sch_inventory.py)) has its own minimal S-expression parser and imports only the standard library.

## Licence notes

- EoStudio is MIT licensed ([`LICENSE`](../../LICENSE), [`NOTICE`](../../NOTICE)).
- The repository records no licence inventory or SBOM for its dependencies or optional extras. Licence compatibility of the optional extras is not verified here.
- Generated code and exported files are produced from user input; the repository states no licence for generated output.
- For PhysicalAI-CAD and the Web Lab, remix and export are allowed only for designs that EI03 marks redistributable; others are view-only (EB:B10, EI25).

## Current state

- Two base dependencies, eight extras, all lower bounds; no lock file ([`pyproject.toml`](../../pyproject.toml)).
- ebuild is a runtime dependency in practice for EmbeddedOS projects but is not declared and has no minimum version ([`README.md`](../../README.md) "Building EmbeddedOS projects").
- The release path depends on ebuild's reusable orchestrator by the mutable tag `@v1` ([`release.yml`](../../.github/workflows/release.yml)).

## Target state (v10.2.1)

- **Engineering dependency, not runtime.** A stack profile declares EoStudio as an engineering dependency only ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) decision 3).
- **Versioned ebuild interface.** EoStudio depends on a versioned EC05 contract, so that a change in ebuild's CLI is detected by a conformance fixture rather than at run time (architecture.md section 3).
- **Identities, not tags.** Locks hold full commit and artifact identities; mutable tags are discovery aliases only ([ADR-202](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-202-product-envelope-references-native-project-files.md) decision 4). Release candidates carry SBOM and provenance prepared through EP6 ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md)).
- **One build engine.** Embedded builds depend on ebuild adapters, not on the 16 other build systems EoStudio drives today (EI21).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No lock file; every Python dependency is a lower bound, so builds and tests are not reproducible from the repository alone | [`pyproject.toml`](../../pyproject.toml); no lock file in the repository root | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| ebuild is used but not declared, with no minimum version or compatibility check | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) module docstring; [`pyproject.toml`](../../pyproject.toml) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| No SBOM or dependency licence inventory | No SBOM file or SBOM job in [`.github/workflows/`](../../.github/workflows/) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| CI tools and container images are pinned by mutable tags (actions `@vN`, `latest`, unversioned pip installs), not by commit or digest | [`.github/workflows/`](../../.github/workflows/), [`docker-compose.yml`](../../docker-compose.yml), [`enterprise/helm/values.yaml`](../../enterprise/helm/values.yaml) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (lock-file row), EI18 ([.github#58](https://github.com/embeddedos-org/.github/issues/58)) |
| The EoS display backend makes an eos native library an undeclared, unplaced dependency | [`eos_display.py`](../../eostudio/platform/eos_display.py) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| Embedded builds still depend on EoStudio's own dispatch to native tools | [`build_system.py`](../../eostudio/core/devtools/build_system.py) | EI21 ([eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140)) |
