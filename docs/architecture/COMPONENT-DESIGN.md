# EoStudio: Component design

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Component table

Owner: every path falls under the single default rule `*` in [`CODEOWNERS`](../../CODEOWNERS) (four administrators). Named owners and backups per repository are open decision OD-7, so no per-component owner is recorded.

| Component | Path | Responsibility (current) |
| --- | --- | --- |
| CLI | [`eostudio/cli/main.py`](../../eostudio/cli/main.py), [`eostudio/cli/enhanced_commands.py`](../../eostudio/cli/enhanced_commands.py) | `click` group `cli` with 38 commands in `main.py`, plus `agent`, `complete`, `workspace`, `plugin`, `voice` and `query` from `enhanced_commands.py` |
| Desktop application | [`eostudio/gui/app.py`](../../eostudio/gui/app.py) | `EoStudioApp`: selects a display backend, discovers and activates plugins, builds menus, keeps an `EditorManager` registry of 13 editor module paths, loads and saves the project file |
| Editors | [`eostudio/gui/editors/`](../../eostudio/gui/editors/) | 13 Tkinter editors: 3D modeler, CAD, image, game, UI designer, product, interior, UML, simulation, database, hardware, IDE, promo |
| Widgets and dialogs | [`eostudio/gui/widgets/`](../../eostudio/gui/widgets/), [`eostudio/gui/dialogs/`](../../eostudio/gui/dialogs/) | Canvas, 3D viewport, timeline, properties, hierarchy, layers, toolbar, colour picker; AI chat, export, settings and design-system dialogs |
| Display backends | [`eostudio/platform/`](../../eostudio/platform/) | `DisplayBackend` abstract base ([`display_backend.py`](../../eostudio/platform/display_backend.py)); Tkinter, macOS, EoS, web canvas over WebSocket, PWA and Electron implementations; `BackendRegistry` and `PlatformDetector` in [`__init__.py`](../../eostudio/platform/__init__.py) |
| Code generators | [`eostudio/codegen/`](../../eostudio/codegen/) | React, React motion, Flutter, Compose, HTML/CSS, web app, WASM, GTK, .NET, desktop, mobile, game engine, database schema, OpenSCAD, firmware projects (`FirmwareGenerator`), device trees (`DeviceTreeGenerator`), UI kit |
| Formats | [`eostudio/formats/`](../../eostudio/formats/) | `EoStudioProject` (`.EoStudio` JSON) in [`project.py`](../../eostudio/formats/project.py); SVG, DXF, STL, OBJ and glTF exporters; STL and DXF importers |
| Build dispatch | [`eostudio/core/devtools/build_system.py`](../../eostudio/core/devtools/build_system.py) | `BuildSystemManager`: detects one of 17 build systems from marker files, runs build, test, clean, run and install commands, parses diagnostics, lists artefacts |
| ebuild front end | [`eostudio/core/devtools/ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) | `EbuildBackend`: translates a `BuildConfig` into an `ebuild` argv for `build`, `test`, `clean`, `monitor` and `configure`; raises `EbuildBackendError` for anything it cannot translate |
| Other developer tools | [`eostudio/core/devtools/`](../../eostudio/core/devtools/), [`eostudio/core/ide/`](../../eostudio/core/ide/) | Test runner, API and database clients, containers, CI/CD, remote SSH, profiler, live preview, security scanner; Git integration, smart diff, language server, debugger, terminal, project and configuration managers, extensions |
| AI assistance | [`eostudio/core/ai/`](../../eostudio/core/ai/) | LLM client, multi-model router, orchestrator, agentic coder, inline completion, chat, review, test and doc generation, voice-to-code (optional extras) |
| Collaboration | [`eostudio/core/collaboration/`](../../eostudio/core/collaboration/) | Operational transformation engine, CRDT operations, presence, comments, session objects |
| Simulation | [`eostudio/core/simulation/`](../../eostudio/core/simulation/) | In-process simulation engine; `EoSimBridge` stub |
| Design and specification libraries | [`eostudio/core/`](../../eostudio/core/) (`ui_flow`, `animation`, `prototyping`, `geometry`, `uml`, `specs`, `scaffold`, `deploy`, `video`, `ui`, `enterprise`) | Design tokens and auto layout, animation timelines, prototype state machines, geometry primitives, UML diagrams, specification and task breakdown, scaffolding, deployment helpers, release video, terminal and web dashboards, an enterprise auth model |
| Plugins | [`eostudio/plugins/`](../../eostudio/plugins/) | `Plugin`, `PluginManager`, `PluginSandbox`, `PluginHook` in [`plugin_base.py`](../../eostudio/plugins/plugin_base.py); `PluginMarketplace`; bundled [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) and [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py) |
| Templates | [`eostudio/templates/samples.py`](../../eostudio/templates/samples.py) | Six built-in sample templates (asserted by [`tests/integration/test_project.py`](../../tests/integration/test_project.py)) |
| Agent skills | [`skills/`](../../skills/) | Skill definitions for template creation, ebuild use and reading KiCad schematics |

## Public interfaces

- **Console script** `EoStudio` ([`pyproject.toml`](../../pyproject.toml) `[project.scripts]`). Command list and working status: [EXECUTION-FLOW.md](EXECUTION-FLOW.md#entry-points).
- **Python API.** The README documents direct use of generators and exporters, for example `from eostudio.codegen.react import ReactGenerator` and `from eostudio.formats.stl import STLExporter` ([`README.md`](../../README.md) "Quick start"), and `BuildSystemManager("path").build()` for builds. No API stability policy exists in the repository.
- **Project file** `.EoStudio` JSON with `name`, `version`, `scenes`, `components`, `metadata` and `settings` (`EoStudioProject.to_dict` in [`eostudio/formats/project.py`](../../eostudio/formats/project.py)). It has no schema identifier and is not an organisation contract.
- **Process interface to ebuild.** `ebuild build | test | clean | monitor | configure` with a fixed flag allowlist per verb (`_BUILD_FLAGS`, `_TEST_FLAGS`, `_CLEAN_FLAGS`, `_MONITOR_FLAGS` in [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py)). This is EoStudio's side of EC05 today.
- **Local network listeners** (started only when the component is used): the web display backend's WebSocket server, default port 8765 ([`web_backend.py`](../../eostudio/platform/web_backend.py)); the web dashboard, default port 7777 (`WebDashboard` in [`eostudio/core/ui/dashboard.py`](../../eostudio/core/ui/dashboard.py)).

## Component diagram

```mermaid
flowchart TB
  cli["cli/main.py and enhanced_commands.py"]
  app["gui/app.py EoStudioApp"]
  editors["gui/editors (13)"]
  platform["platform: DisplayBackend registry"]
  plugins["plugins: PluginManager, hooks"]
  codegen["codegen generators"]
  formats["formats: project, SVG, DXF, STL, OBJ, glTF"]
  bsm["core/devtools/build_system.py BuildSystemManager"]
  ebe["core/devtools/ebuild_backend.py EbuildBackend"]
  ai["core/ai (optional)"]
  sim["core/simulation: engine, EoSimBridge stub"]
  cli --> app
  cli --> bsm
  cli --> ai
  cli --> plugins
  app --> platform
  app --> plugins
  app --> formats
  app -.->|"module path only"| editors
  editors --> codegen
  editors --> formats
  bsm -->|"build.yaml"| ebe
  bsm -->|"other markers or Make fallback"| native["native build tools"]
  ebe --> ebuild["ebuild executable"]
  plugins --> eosimp["eosim_plugin"]
  plugins --> eofficep["eoffice_plugin"]
  eosimp --> sim
```

## Extension points

| Extension point | Path | Mechanism |
| --- | --- | --- |
| Plugins | [`eostudio/plugins/plugin_base.py`](../../eostudio/plugins/plugin_base.py) | `PluginManager.discover()` reads `manifest.json` under `~/.EoStudio/plugins/<id>/`; a plugin subclasses `Plugin` and handles `PluginHook` events: `on_design_change`, `on_export`, `on_build`, `on_simulate`, `on_save`, `on_load`, `pre_codegen`, `post_codegen`, `on_error` |
| Plugin marketplace | [`eostudio/plugins/marketplace.py`](../../eostudio/plugins/marketplace.py) | `PluginMarketplace` model used by `EoStudio plugin search/install/list/update/uninstall` |
| IDE extensions | [`eostudio/core/ide/extensions.py`](../../eostudio/core/ide/extensions.py) | `ExtensionRegistry` and `ExtensionManager` |
| Display backends | [`eostudio/platform/__init__.py`](../../eostudio/platform/__init__.py) | `BackendRegistry.register(platform_id, factory, priority)`; built-ins: `windows`, `linux`, `macos`, `eos`, `browser` |
| Build systems | [`eostudio/core/devtools/build_system.py`](../../eostudio/core/devtools/build_system.py) | `BuildSystem` enum, `_DETECTION_ORDER` and `_DEFAULT_CONFIGS`; not a plug-in API |
| Code generators | [`eostudio/codegen/`](../../eostudio/codegen/) | One class per target; no registry |

## Current state

- `BuildSystemManager` lists 17 build systems (`BuildSystem` enum: `EBUILD` plus npm, yarn, pnpm, pip, poetry, uv, cargo, go, gradle, maven, cmake, make, dotnet, swift, buck, bazel). `build.yaml` is matched first and routed to `EbuildBackend`; when no marker matches, detection returns `MAKE` (`detect()` in [`build_system.py`](../../eostudio/core/devtools/build_system.py)). This is the "parallel dispatcher" that EI21 migrates.
- `EbuildBackend` is covered by [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py), which runs a stub executable, not a real ebuild.
- The hardware editor ([`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py)) offers schematic, PCB, board configuration and BOM views with CSV export. `FirmwareGenerator` produces firmware project files (C sources, linker scripts, Makefiles, CMakeLists, HAL drivers, device trees, startup code) for `eos`, `baremetal`, `freertos`, `zephyr` and `linux` as an in-memory dictionary ([`codegen/hardware.py`](../../eostudio/codegen/hardware.py)). There is no link to the hardware repository's validation workspace and no draft or approval label in the output.
- `EditorManager.open_editor()` records the editor's module path and a state string; `eostudio/gui/app.py` does not import the editor modules. Whether `EoStudio launch` opens a working editor is not verified.
- `EoSimPlugin` imports the `eosim` package if installed and otherwise uses a built-in list of 22 platform names ([`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py)); `EoSimBridge.run_simulation` raises `NotImplementedError` ([`eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py)).
- [`docs/architecture.md`](../architecture.md) describes core engines for rendering, physics, CAD, image and game. No package with those names exists under [`eostudio/core/`](../../eostudio/core/).

## Target state (v10.2.1)

- **EP0 UI adapter.** EoStudio is an adapter over ebuild planes EP1 to EP4, not a second build engine ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) decision 4). `EbuildBackend` becomes the EC05 consumer with a conformance fixture (architecture.md section 3).
- **Dispatcher boundary (EI21).** Embedded targets go only through ebuild adapters; generic web and mobile builds are a documented exception; no silent fallback.
- **PhysicalAI-CAD workspace (EI25, proposed).** New component: draft circuit, schematic and BOM editing with explicit units and unknown component facts flagged; drafts go to the hardware-owned validation workspace; no protected output or cache restore from a draft; UI state labels draft, validation blocked, build verified, physical verified and released.
- **Draft, validation and generation boundary (EI07).** Read-only local draft and remix; no hidden remote execution; EoStudio routes embedded builds through ebuild adapters.
- **EC13 bridge (EB:B10, EI07).** New component producing the web, local and worker bridge for the proposed Web Lab.
- **Native project files stay authoritative** ([ADR-202](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-202-product-envelope-references-native-project-files.md)): detection is read-only and overlays are opt-in.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Build dispatcher runs 16 non-ebuild build systems itself and falls back to Make; no documented generic-build exception | `BuildSystem` enum and `detect()` in [`build_system.py`](../../eostudio/core/devtools/build_system.py) | EI21 ([eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140)) |
| No PhysicalAI-CAD workspace; the hardware editor has no hand-off to the validation workspace and no state labels | [`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py) | EI25 ([EoStudio#152](https://github.com/embeddedos-org/EoStudio/issues/152)) |
| The design does not say whether EoStudio's firmware-project and device-tree generators are draft output or protected output under ADR-205; their output carries no draft label | [`codegen/hardware.py`](../../eostudio/codegen/hardware.py), [`codegen/device_tree.py`](../../eostudio/codegen/device_tree.py); ADR-205 decision 1; EB:B02a names `generate-project` and `generate-board` as ebuild protected writers | EI07 ([EoStudio#149](https://github.com/embeddedos-org/EoStudio/issues/149)) |
| `EbuildBackend` has no conformance fixture against a real ebuild | [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) uses a stub executable; architecture.md section 3 EP0 row | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| EoSim integration is a stub with a built-in platform list | [`eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py), [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) | [EoStudio#44](https://github.com/embeddedos-org/EoStudio/issues/44) |
| Legacy architecture document names core engines that do not exist | [`docs/architecture.md`](../architecture.md) "System Overview" and "Module Relationships"; no `rendering`, `physics`, `cad`, `image` or `game` package under [`eostudio/core/`](../../eostudio/core/) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| README says `EoStudio launch` starts the GUI on an editor; the app records the editor's module path without importing it (not verified) | [`README.md`](../../README.md) "What it does"; `EditorManager` in [`eostudio/gui/app.py`](../../eostudio/gui/app.py) | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) (step "Keep README claims consistent with evidence") |
