# EoStudio: System overview

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Purpose and scope

EoStudio is the editing and workspace experience of the EoS ecosystem (adoption map role). Its target responsibility in the organisation architecture (section 2, ownership table) is "IDE and workspace, visual editing, draft CAD and 3D preview, debugging UX, user-reviewed changes". In the engineering planes it is part of EP0 Experience ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md)).

What the repository contains today (each item cites the path that holds it):

- A Python package `eostudio` with console script `EoStudio = "eostudio.cli.main:cli"` ([`pyproject.toml`](../../pyproject.toml)).
- A desktop application object, `EoStudioApp`, that picks a display backend, discovers plugins and registers 13 editors ([`eostudio/gui/app.py`](../../eostudio/gui/app.py), [`eostudio/gui/editors/`](../../eostudio/gui/editors/)).
- Code generators for web, mobile, desktop, game, database, hardware firmware skeletons, OpenSCAD and device trees ([`eostudio/codegen/`](../../eostudio/codegen/)).
- 2D and 3D formats (SVG, DXF, STL, OBJ, glTF) and the `.EoStudio` JSON project file ([`eostudio/formats/`](../../eostudio/formats/)).
- Developer tools: build-system detection and dispatch, an ebuild front end, a test runner, API and database clients, containers, CI/CD helpers, remote SSH, profiling and live preview ([`eostudio/core/devtools/`](../../eostudio/core/devtools/)).
- Optional AI assistance with OpenAI, Anthropic or a local Ollama backend ([`eostudio/core/ai/`](../../eostudio/core/ai/)).
- A plugin base class, marketplace model and two bundled plugins for EoSim and eOffice ([`eostudio/plugins/`](../../eostudio/plugins/)).
- Three agent skills and the org-wide skills format description ([`skills/`](../../skills/), [`docs/agent-skills-catalog.md`](../agent-skills-catalog.md)), and role briefs for engineering agents ([`.ai/`](../../.ai/), [`AGENTS.md`](../../AGENTS.md)).
- Design-side libraries for UI flow, animation, prototyping, geometry, UML, specifications, scaffolding, video and dashboards ([`eostudio/core/`](../../eostudio/core/)).
- Packaging for containers and a hosted deployment ([`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml), [`enterprise/`](../../enterprise/)).

All 37 subsystems are described one by one in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#subsystems).

## Out of scope

Per the organisation architecture (section 2, "explicitly not owned"):

- Another native build engine. Embedded builds belong to ebuild adapters (EI21).
- Final hardware authority. V0 to V4 validation belongs to ePhysicalAI-PCB-Hardware-Designs; protected generation belongs to ebuild `HardwareGenerationGate` ([ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md)).
- Release signing, device programming and field update ([ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) decision 1).
- Anything on a deployed device: no toolchain or IDE is required on a target ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) decision 3).
- The Web Lab hosting route, which belongs to `www.embeddedos.org` and is open decision OD-3.

## Context diagram

Current state. Dashed edges are optional at run time or proposed.

```mermaid
flowchart TB
  user["Developer (local workstation)"]
  subgraph eostudio_repo["EoStudio repository"]
    cli["CLI: eostudio/cli/main.py"]
    gui["Desktop app: eostudio/gui/app.py"]
    core["Libraries: codegen, formats, core/devtools, core/ai"]
    plugins["Plugins: eostudio/plugins/"]
  end
  user --> cli
  user --> gui
  cli --> core
  gui --> core
  gui --> plugins
  core -->|"argv, build.yaml projects"| ebuild["ebuild CLI (separate install)"]
  core -->|"generic projects"| native["Native tools: npm, cargo, make, cmake and others"]
  plugins -.->|"Python import, optional"| eosim["EoSim package"]
  plugins -.->|"HTTP localhost:3001, optional"| eoffice["eOffice backend"]
  core -.->|"optional extras"| llm["AI model backends: OpenAI, Anthropic, Ollama"]
  skills["Agent skills: skills/"] -.->|"read by"| agents["External coding agents"]
  core -.->|"EoS display backend (unplaced)"| eosdev["EoS system with libeos_display"]
  ci["GitHub Actions: .github/workflows/"] --> eostudio_repo
  ci -->|"release.yml"| orch["ebuild reusable orchestrator @v1"]
```

## Deployment or build targets

| Target | Where defined | Status |
| --- | --- | --- |
| Python package (setuptools, Python 3.10 or newer) | [`pyproject.toml`](../../pyproject.toml) | Installed with `pip install -e ".[dev]"` in CI ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)). No package-registry publication is verified |
| Desktop GUI | [`eostudio/gui/app.py`](../../eostudio/gui/app.py), [`eostudio/platform/tkinter_backend.py`](../../eostudio/platform/tkinter_backend.py) | Needs Tkinter and a display ([`README.md`](../../README.md)) |
| Other display backends: web canvas, PWA, Electron, macOS, EoS | [`eostudio/platform/`](../../eostudio/platform/) | Selected by `PlatformDetector` from environment variables such as `EOSTUDIO_WEB` and `EOS_DISPLAY` ([`eostudio/platform/__init__.py`](../../eostudio/platform/__init__.py)); end-to-end use not verified |
| Container image | [`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml) | The image's default command prints CLI help. The compose service runs a `dashboard` subcommand that the CLI does not define (see [Gaps](#gaps)) |
| Enterprise image and Helm chart | [`enterprise/docker/Dockerfile`](../../enterprise/docker/Dockerfile), [`enterprise/helm/Chart.yaml`](../../enterprise/helm/Chart.yaml), [`enterprise/helm/values.yaml`](../../enterprise/helm/values.yaml) | Hosted EoStudio on Docker or Kubernetes; not exercised by any workflow; not verified; no placement in the design (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| EoS system display | [`eostudio/platform/eos_backend.py`](../../eostudio/platform/eos_backend.py), [`eostudio/platform/eos_display.py`](../../eostudio/platform/eos_display.py) | Selected when `EOS_DISPLAY`, `/proc/eos` or `EOS_ROOT` is present; needs `libeos_display` from an eos build; not verified; conflicts with ADR-201 decision 3 (gap) |
| Product page and MkDocs site | [`docs/site/`](../site/), [`mkdocs.yml`](../../mkdocs.yml), [`.github/workflows/deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) | Deployed on push to `master` when `docs/site/**` changes |
| Release artefacts | [`.github/workflows/release.yml`](../../.github/workflows/release.yml) | Tag-triggered call to the ebuild reusable orchestrator at `@v1`; `embeddedos-org/ebuild` has no `v1` ref and no `.github/workflows/_reusable-orchestrator.yml` on its default branch (GitHub API returned 404 for both on 2026-12-15). No release of the current package version is verified (see [EXECUTION-FLOW.md](EXECUTION-FLOW.md)) |

## Current state

- Maturity: Experimental (adoption map; [`README.md`](../../README.md) "Status").
- The CLI defines 38 commands in [`eostudio/cli/main.py`](../../eostudio/cli/main.py) and registers six more from [`eostudio/cli/enhanced_commands.py`](../../eostudio/cli/enhanced_commands.py), two of which replace same-named commands (`agent`, `plugin`), giving 42 top-level names by static count. The README lists 31 of them as not working; the audit ID printed in the adoption map is EOSTUDIO-05.
- Embedded builds: a project with `build.yaml` is routed to the `ebuild` CLI by `BuildSystemManager` ([`eostudio/core/devtools/build_system.py`](../../eostudio/core/devtools/build_system.py)) through `EbuildBackend` ([`eostudio/core/devtools/ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py)). All other projects go to one of 16 other build systems or, when no marker matches, to Make.
- Hardware: a Tkinter hardware editor for schematic capture, PCB layout, board configuration and BOM exists ([`eostudio/gui/editors/hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py)), and firmware-project and device-tree generators exist ([`eostudio/codegen/hardware.py`](../../eostudio/codegen/hardware.py), [`eostudio/codegen/device_tree.py`](../../eostudio/codegen/device_tree.py)). None of these is the PhysicalAI-CAD workspace.
- Simulation: `EoSimBridge` is a stub ([`eostudio/core/simulation/eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py)).
- Test suite: `pytest` over `tests/` on Ubuntu, Windows and macOS with Python 3.10 to 3.12 ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)). The CI run for e99e637 on `master` concluded success (observed with `gh run list` on 2026-12-15). No coverage percentage is claimed here; the CI gate is `--cov-fail-under=35`.

## Place in the design flows

EoStudio appears in the organisation design as the node ST "Engineering entry: EoStudio, CLI, Web Lab proposed" (`diagrams/01-ecosystem.mmd`), the node IDE "EoStudio" with an edge to ebuild (`diagrams/02-ownership-and-dependencies.mmd`), stages 1 to 4 of the end-to-end flow, the "Draft editing and preview" authority in zone Z5, the Build/SDK/CI catalog cluster, register V1034 and contracts EC05 (consumer) and EC13 (producer). Every row, with its status and evidence, is in the [design-flow traceability table](README.md#design-flow-traceability).

## Target state (v10.2.1)

- **EP0 adapter over ebuild.** One plan, result and diagnostic contract shared by the CLI, EoStudio and CI (ADR-201; EC05). `ebuild_backend.py` gets a conformance fixture (architecture.md section 3, EP0 row).
- **Embedded targets through ebuild adapters only.** The build dispatcher routes embedded targets through ebuild; generic web and mobile builds are a documented exception with no silent fallback (EI21).
- **Working project path.** A tested `new`, open, edit and export path is the prerequisite for EB:B10 and EI25; a CLI smoke test runs every command (adoption map action, EOSTUDIO-05).
- **PhysicalAI-CAD (proposed).** A desktop draft workspace for circuit, schematic and BOM with explicit units, which hands drafts to the hardware-owned validation workspace and labels draft, validation blocked, build verified, physical verified and released states (EI25, EI07, [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md)).
- **Web Lab (proposed).** A browser edition behind the EC13 bridge on a path decided by OD-3 (proposal `/eostudio/lab/`), with no-login open, remix, edit and export of redistributable designs only (EB:B10).
- **Two journeys.** EoStudio serves Journey A (import an existing native project read-only) and Journey B (local draft of a new product) without an account, cloud service or model ([ADR-204](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-204-two-entry-journeys-and-three-release-scopes.md)); pilots EI11a (early lane) and EI11b (G6).
- **Evidence hygiene.** Committed large media removed with owner approval; conditional uploads; workflows inside the organisation allowlist (EI18).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Most CLI commands fail; the project `new` and `export` commands import modules that do not exist, and CLI tests only call `--help` and `--version` | [`README.md`](../../README.md) "Status"; `eostudio/cli/main.py` (`new` imports `eostudio.core.project`, `export` imports `eostudio.core.exporter`, neither present); [`tests/integration/test_project.py`](../../tests/integration/test_project.py) `TestCLISmokeTests` | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) (EOSTUDIO-05); prerequisite of EB:B10 and EI25 |
| PhysicalAI-CAD workspace and Web Lab do not exist | No such module under [`eostudio/`](../../eostudio/); organisation glossary "PhysicalAI-CAD", "Web Lab" | EI25 ([EoStudio#152](https://github.com/embeddedos-org/EoStudio/issues/152)), EB:B10 ([EoStudio#148](https://github.com/embeddedos-org/EoStudio/issues/148)) |
| The EoS display backend places the EoStudio GUI on an EoS system, outside the engineering plane (ADR-201 decision 3) | [`eos_backend.py`](../../eostudio/platform/eos_backend.py), [`eos_display.py`](../../eostudio/platform/eos_display.py) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| Hosted and enterprise deployment has no placement in the design | [`enterprise/`](../../enterprise/) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| The compose deployment runs a CLI subcommand that does not exist (`dashboard`) | [`docker-compose.yml`](../../docker-compose.yml) `command:`; no `dashboard` command in [`eostudio/cli/main.py`](../../eostudio/cli/main.py) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
