# EoStudio: Component design

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file has one subsection per top-level subsystem of the repository at e99e637 (rule 9 of the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md)). The subsystem list comes from `git ls-files`; it goes one level deeper inside `eostudio/` and `eostudio/core/`, where one directory holds several independent parts. Line counts are Python lines read with `wc -l` at e99e637 and indicate size only. The table that maps every subsystem to the file that describes it is at the end of the [README document index](README.md#subsystem-coverage).

## Component table

Owner: every path falls under the single default rule `*` in [`CODEOWNERS`](../../CODEOWNERS) (four administrators). Named owners and backups per repository are open decision OD-7, so no per-component owner is recorded.

| # | Subsystem | Path | Size | Responsibility (current) | Design home (v10.2.1) |
| --- | --- | --- | --- | --- | --- |
| 1 | CLI | [`eostudio/cli/`](../../eostudio/cli/) | 1,541 lines | `click` group `cli`: 38 commands in `main.py` plus six registered from `enhanced_commands.py` | EP0 Experience (ADR-201) |
| 2 | Desktop application shell | [`eostudio/gui/app.py`](../../eostudio/gui/app.py) | 309 lines | `EoStudioApp`, `EditorManager` | EP0 Experience |
| 3 | Editors | [`eostudio/gui/editors/`](../../eostudio/gui/editors/) | 6,423 lines | 13 Tkinter editor frames | EP0; the hardware editor is the nearest seed of PhysicalAI-CAD (EI25) |
| 4 | Widgets and dialogs | [`eostudio/gui/widgets/`](../../eostudio/gui/widgets/), [`eostudio/gui/dialogs/`](../../eostudio/gui/dialogs/) | 3,022 lines | Reusable Tkinter panels and dialogs | EP0 |
| 5 | Display backends | [`eostudio/platform/`](../../eostudio/platform/) | 1,845 lines | `DisplayBackend` abstraction and six implementations | EP0 for workstation backends; the EoS backend has no home (see [Gaps](#gaps)) |
| 6 | Code generators | [`eostudio/codegen/`](../../eostudio/codegen/) | 8,966 lines | Application, database, CAD, firmware and device-tree generators | EP0 draft output; firmware and device-tree output overlaps the BSP/HAL cluster (eos) and EC04 |
| 7 | Formats | [`eostudio/formats/`](../../eostudio/formats/) | 1,159 lines | `.EoStudio` project file; SVG, DXF, STL, OBJ, glTF | EP0; ES04 geometry consumer (not implemented) |
| 8 | Plugins | [`eostudio/plugins/`](../../eostudio/plugins/) | 2,103 lines | Plugin runtime, marketplace, EoSim and eOffice plugins | EP0; EoSim owns EP5, eOffice sits in the Enterprise cluster |
| 9 | Templates | [`eostudio/templates/`](../../eostudio/templates/) | 716 lines | Six built-in project templates | Journey B entry (ADR-204), not placed by name |
| 10 | Promo demo templates | [`eostudio/promo/`](../../eostudio/promo/) | 221 lines | Manim demo-scene builder | No home (marketing tooling) |
| 11 | Developer tools | [`eostudio/core/devtools/`](../../eostudio/core/devtools/) | 6,546 lines | Build dispatch, ebuild front end, test runner, API, database, containers, CI/CD, remote, profiler, live preview, scanner | EP0 adapter over ebuild (EC05); EI21 boundary |
| 12 | IDE services | [`eostudio/core/ide/`](../../eostudio/core/ide/) | 10,267 lines | Language servers, debugger, Git, terminal, syntax, configuration, projects, extensions, settings sync | EP0 ("debugging UX", architecture.md section 2) |
| 13 | AI assistance | [`eostudio/core/ai/`](../../eostudio/core/ai/) | 5,857 lines | LLM clients, model router, agents, completion, review, test and doc generation, voice | Register V1034 for the coding agents; otherwise no home (see [Gaps](#gaps)) |
| 14 | Collaboration | [`eostudio/core/collaboration/`](../../eostudio/core/collaboration/) | 868 lines | Operational transformation, CRDT, presence, comments | No home |
| 15 | Simulation | [`eostudio/core/simulation/`](../../eostudio/core/simulation/) | 232 lines | Block-diagram engine; `EoSimBridge` stub | EP5 belongs to EoSim; EoStudio is a client |
| 16 | UI flow and design system | [`eostudio/core/ui_flow/`](../../eostudio/core/ui_flow/) | 1,040 lines | Design tokens, auto layout, responsive rules, variants | EP0 visual editing |
| 17 | Animation | [`eostudio/core/animation/`](../../eostudio/core/animation/) | 1,232 lines | Keyframes, springs, timelines, presets | EP0 visual editing |
| 18 | Prototyping | [`eostudio/core/prototyping/`](../../eostudio/core/prototyping/) | 1,277 lines | State machines, interactions, gestures, transitions, player | EP0 visual editing |
| 19 | Geometry | [`eostudio/core/geometry/`](../../eostudio/core/geometry/) | 439 lines | Vectors, matrices, meshes, curves, transforms | EP0 draft CAD and 3D preview |
| 20 | UML | [`eostudio/core/uml/`](../../eostudio/core/uml/) | 199 lines | Class diagrams and code generation from them | EP0 |
| 21 | Specifications | [`eostudio/core/specs/`](../../eostudio/core/specs/) | 1,111 lines | Requirements, design and technical specs, task breakdown | No home |
| 22 | Scaffolding | [`eostudio/core/scaffold/`](../../eostudio/core/scaffold/) | 1,679 lines | 40 project scaffolding templates | EP0 (non-embedded projects) |
| 23 | Deployment helpers | [`eostudio/core/deploy/`](../../eostudio/core/deploy/) | 518 lines | Deploy generated web apps to hosting services | No home |
| 24 | Video | [`eostudio/core/video/`](../../eostudio/core/video/) | 2,362 lines | Compositor, recorder, exporter, promo and release videos | No home (documentation and marketing tooling) |
| 25 | Dashboards | [`eostudio/core/ui/`](../../eostudio/core/ui/) | 937 lines | Terminal dashboard, command palette, web dashboard | EP0 |
| 26 | Enterprise authentication model | [`eostudio/core/enterprise/`](../../eostudio/core/enterprise/) | 165 lines | `AuthManager` with providers, permissions, sessions, audit list | No home; identity belongs to eSec (ADR-207 decision 8) |
| 27 | Security scanning for user code | [`eostudio/core/security/`](../../eostudio/core/security/) | 508 lines | Pattern and dependency scanner offered to IDE users | EP0 developer feature; not a control on EoStudio |
| 28 | Test suite | [`tests/`](../../tests/) | 49 files, 9,136 lines | `pytest` and `unittest` suites | EP5 component tests (register F07) |
| 29 | Documentation collection | [`docs/`](../), [`mkdocs.yml`](../../mkdocs.yml) | 44 files | Guides, book, Wiki snapshot, product page, this set | Register F12 (component docs) |
| 30 | CI workflows | [`.github/workflows/`](../../.github/workflows/) | 13 files | CI, scanning, release, docs and media builds | Allowlisted workflows (EI18); see [EXECUTION-FLOW.md](EXECUTION-FLOW.md) |
| 31 | Agent skills | [`skills/`](../../skills/) | 5 files | Three agent skills | No home in v10.2.1 (see [Gaps](#gaps)) |
| 32 | Agent process documents | [`.ai/`](../../.ai/), [`AGENTS.md`](../../AGENTS.md), [`ORCHESTRATION.md`](../../ORCHESTRATION.md), [`HANDOFF.md`](../../HANDOFF.md), [`MODES.md`](../../MODES.md), [`TASKS.md`](../../TASKS.md), [`MEMORY.md`](../../MEMORY.md), [`VERIFY.md`](../../VERIFY.md), [`QUALITY.md`](../../QUALITY.md), [`TESTING.md`](../../TESTING.md), [`CLAUDE.md`](../../CLAUDE.md), [`SECURITY-STANDARDS.md`](../../SECURITY-STANDARDS.md) | 21 files | Role briefs and rules for engineering agents | Register V1034 (engineering agents and release authority) |
| 33 | Enterprise deployment | [`enterprise/`](../../enterprise/) | 5 files | Docker image, compose file, Helm chart, deployment guide | No home (see [Gaps](#gaps)) |
| 34 | Container build | [`Dockerfile`](../../Dockerfile), [`docker-compose.yml`](../../docker-compose.yml) | 2 files | Container image and compose services | Not placed |
| 35 | Promotional media and scripts | [`promo/`](../../promo/) | 651 files, about 98 MB | Narration, voice and video scripts; rendered media | EI18 (committed large media) |
| 36 | Examples | [`examples/`](../../examples/) | 1 file | README that names five example projects | Not placed |
| 37 | Packaging and repository metadata | [`pyproject.toml`](../../pyproject.toml), [`run_all_tests.py`](../../run_all_tests.py), [`CITATION.cff`](../../CITATION.cff), [`codecov.yml`](../../codecov.yml), [`.coveragerc`](../../.coveragerc), [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt) | 7 files | Package definition, local test runner, citation, coverage settings, LLM index | EI35 (one version source); EC07 component release (target) |

## Public interfaces

- **Console script** `EoStudio` ([`pyproject.toml`](../../pyproject.toml) `[project.scripts]`). Command list and working status: [EXECUTION-FLOW.md](EXECUTION-FLOW.md#entry-points).
- **Python API.** The README documents direct use of generators and exporters, for example `from eostudio.codegen.react import ReactGenerator` and `from eostudio.formats.stl import STLExporter` ([`README.md`](../../README.md) "Quick start"), and `BuildSystemManager("path").build()` for builds. No API stability policy exists in the repository.
- **Project file** `.EoStudio` JSON with `name`, `version`, `scenes`, `components`, `metadata` and `settings` (`EoStudioProject.to_dict` in [`eostudio/formats/project.py`](../../eostudio/formats/project.py)). It has no schema identifier and is not an organisation contract.
- **Process interface to ebuild.** `ebuild build | test | clean | monitor | configure` with a fixed flag allowlist per verb (`_BUILD_FLAGS`, `_TEST_FLAGS`, `_CLEAN_FLAGS`, `_MONITOR_FLAGS` in [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py)). This is EoStudio's side of EC05 today.
- **Plugin interface.** `Plugin` subclasses, `manifest.json` and the `PluginHook` events ([`plugin_base.py`](../../eostudio/plugins/plugin_base.py)); see [Extension points](#extension-points).
- **Agent skills.** `SKILL.md` files under [`skills/`](../../skills/), following the format in [`docs/agent-skills-catalog.md`](../agent-skills-catalog.md).
- **Network listeners** (started only when the component is used): the web display backend's WebSocket server, default port 8765 ([`web_backend.py`](../../eostudio/platform/web_backend.py)); the web dashboard, default port 7777 (`WebDashboard.DEFAULT_PORT` in [`eostudio/core/ui/dashboard.py`](../../eostudio/core/ui/dashboard.py)). `CollabServer.start()` in [`collab_server.py`](../../eostudio/core/collaboration/collab_server.py) sets an in-memory flag and opens no socket.
- **Outbound clients** (optional): AI model backends ([`llm_client.py`](../../eostudio/core/ai/llm_client.py), [`multi_model_router.py`](../../eostudio/core/ai/multi_model_router.py)), the eOffice backend ([`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py)), a plugin catalog URL ([`marketplace.py`](../../eostudio/plugins/marketplace.py)), an extension registry ([`extensions.py`](../../eostudio/core/ide/extensions.py)) and a settings-sync endpoint ([`cloud.py`](../../eostudio/core/ide/cloud.py)).

## Component diagram

Current state, package level.

```mermaid
flowchart TB
  cli["cli/main.py and enhanced_commands.py"]
  app["gui/app.py EoStudioApp"]
  editors["gui/editors (13)"]
  widgets["gui/widgets and gui/dialogs"]
  platform["platform: DisplayBackend registry"]
  plugins["plugins: PluginManager, hooks"]
  codegen["codegen generators"]
  formats["formats: project, SVG, DXF, STL, OBJ, glTF"]
  bsm["core/devtools/build_system.py BuildSystemManager"]
  ebe["core/devtools/ebuild_backend.py EbuildBackend"]
  ide["core/ide services"]
  ai["core/ai (optional extras)"]
  design["core: ui_flow, animation, prototyping, geometry, uml"]
  sim["core/simulation: engine, EoSimBridge stub"]
  cli --> app
  cli --> bsm
  cli --> ai
  cli --> plugins
  cli --> codegen
  app --> platform
  app --> plugins
  app --> formats
  app -.->|"module path only"| editors
  editors --> widgets
  editors --> codegen
  editors --> formats
  editors --> design
  editors --> ide
  editors --> sim
  bsm -->|"build.yaml"| ebe
  bsm -->|"other markers or Make fallback"| native["native build tools"]
  ebe --> ebuild["ebuild executable"]
  plugins --> eosimp["eosim_plugin"]
  plugins --> eofficep["eoffice_plugin"]
  eosimp -.->|"optional import"| eosim["eosim package"]
```

## Subsystems

### 1. CLI (`eostudio/cli/`)

- **Path:** [`eostudio/cli/main.py`](../../eostudio/cli/main.py) (1,085 lines), [`eostudio/cli/enhanced_commands.py`](../../eostudio/cli/enhanced_commands.py) (456 lines).
- **Responsibility:** the `EoStudio` console script; one `click` group that dispatches to every other subsystem.
- **Public interface:** 38 `@cli.command()` functions in `main.py`: `launch`, `export`, `codegen`, `teach`, `ask`, `uml-codegen`, `simulate`, `dbgen`, `ide`, `new`, `react-motion`, `generate-ui`, `design-system`, `screenshot-to-ui`, `promo`, `prototype`, `palette`, `spec`, `agent`, `ui-kit`, `deploy`, `build`, `init`, `test`, `lint`, `api`, `db`, `docker`, `remote`, `security`, `profile`, `scaffold`, `collab`, `ai`, `plugin`, `config`, `update`, `release-video`. `enhanced_commands.py` adds `agent` (`agent_cmd`, options `--workspace`, `--dry-run`, `--auto-commit`, `--model`), `complete`, the `workspace` group (`index`, `search`, `health`, `docs`), the `plugin` group (`search`, `install`, `list`, `update`, `uninstall`), `voice` and `query`. The `cli.add_command` calls at the end of `main.py` replace its own `agent` and `plugin` commands.
- **Internal structure:** each command imports its subsystem inside the function body, so a missing optional dependency fails only that command. `main()` is the `python -m` entry point.
- **Dependencies:** `click`; every other `eostudio` package on demand.
- **Tests:** [`tests/integration/test_project.py`](../../tests/integration/test_project.py) (`TestCLISmokeTests`: `--help` and `--version`), [`tests/unit/test_cli_test_command.py`](../../tests/unit/test_cli_test_command.py), [`tests/unit/test_go_run_file_verbose.py`](../../tests/unit/test_go_run_file_verbose.py) and [`tests/unit/test_maven_test_totals.py`](../../tests/unit/test_maven_test_totals.py) (the `test` command), [`tests/integration/test_release_video.py`](../../tests/integration/test_release_video.py).

```mermaid
flowchart LR
  cli["cli group (main.py)"]
  cli --> gui["launch, ide: gui/app.py"]
  cli --> gen["codegen, dbgen, uml-codegen, react-motion, ui-kit: codegen"]
  cli --> fmt["new, export: formats and templates"]
  cli --> dev["build, test, lint, init, api, db, docker, remote, profile, security, deploy, scaffold: core/devtools and core"]
  cli --> ai["ask, ai, teach, spec, prototype, palette, generate-ui, screenshot-to-ui: core/ai and core/specs"]
  cli --> media["promo, release-video: core/video"]
  cli --> misc["collab, config, update, simulate"]
  enh["enhanced_commands.py"] -->|"add_command"| cli
  enh --> agent["agent: AgenticCoder"]
  enh --> ws["workspace: WorkspaceIntelligence"]
  enh --> plug["plugin: PluginMarketplace"]
  enh --> other["complete, voice, query: InlineCompletionEngine, VoiceToCode, MultiModelRouter"]
```

### 2. Desktop application shell (`eostudio/gui/app.py`)

- **Path:** [`eostudio/gui/app.py`](../../eostudio/gui/app.py).
- **Responsibility:** start the desktop application: pick a display backend, discover and activate plugins, keep the editor registry, load and save the project file.
- **Public interface:** `EoStudioApp(editor, theme)` with `init`, `run`, `set_status`, `load_project`, `save_project`, `shutdown`, `editor_manager`, `plugin_manager`; `EditorManager` with `open_editor`, `close_editor`, `active_editor`, `list_editors`, `list_open`.
- **Internal structure:** `EditorManager` maps 13 editor keys (`3d`, `cad`, `paint`, `game`, `ui`, `product`, `interior`, `uml`, `simulation`, `database`, `hardware`, `ide`, `promo`) to module paths and records the open editor and a state string; it does not import the editor modules. With no editor given it opens `3d`.
- **Dependencies:** `eostudio.platform` (`get_backend`), `eostudio.plugins` (`PluginManager`), `eostudio.formats.project`.
- **Tests:** no behavioural test; [`tests/unit/test_all_modules_import.py`](../../tests/unit/test_all_modules_import.py) checks that the module imports.

### 3. Editors (`eostudio/gui/editors/`)

- **Path:** [`eostudio/gui/editors/`](../../eostudio/gui/editors/).
- **Responsibility:** the visual editing surfaces. Each editor is a `tk.Frame` subclass.
- **Public interface:** `IDEEditor` ([`ide_editor.py`](../../eostudio/gui/editors/ide_editor.py), 2,292 lines: tabs, `open_file`, `save`, `command_palette` and editing commands), `UIDesigner` ([`ui_designer.py`](../../eostudio/gui/editors/ui_designer.py), 1,310 lines), `UMLEditor` ([`uml_editor.py`](../../eostudio/gui/editors/uml_editor.py), 709 lines), `HardwareEditor` ([`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py), 615 lines: schematic, PCB, board configuration, BOM with CSV export, `set_plugin_manager`), `SimulationEditor` ([`simulation_editor.py`](../../eostudio/gui/editors/simulation_editor.py), 572 lines), `PromoEditor` ([`promo_editor.py`](../../eostudio/gui/editors/promo_editor.py), 425 lines), `CADEditor` ([`cad_editor.py`](../../eostudio/gui/editors/cad_editor.py), 190 lines). Six editors (`Modeler3DEditor`, `ImageEditor`, `GameEditor`, `ProductDesigner`, `InteriorEditor`, `DatabaseEditor`) are 44-line frames with a header label and an empty canvas.
- **Internal structure:** every module guards its `tkinter` import and raises `ImportError` without a display. `HardwareEditor` imports `FirmwareGenerator` from `codegen/hardware.py` and fires `PluginHook.ON_SIMULATE` through the plugin manager; it shows "PASS" or "FAIL" from the first hook result's `success` field, and "EoSim plugin not available" when no plugin answers.
- **Dependencies:** `tkinter`, `eostudio.gui.widgets`, `eostudio.codegen`, `eostudio.core` libraries, `eostudio.plugins`.
- **Tests:** no editor module is imported by a behavioural test; the import check only.

```mermaid
flowchart TB
  mgr["EditorManager (13 keys)"]
  mgr --> full["Working frames: ide, ui, uml, hardware, simulation, promo, cad"]
  mgr --> stub["Placeholder frames: 3d, paint, game, product, interior, database"]
  full --> hw["HardwareEditor"]
  hw --> fw["codegen/hardware.py FirmwareGenerator"]
  hw -->|"PluginHook.ON_SIMULATE"| pm["PluginManager"]
  pm --> eosimp["EoSimPlugin"]
  hw --> bom["BOM CSV export"]
  full --> ide["IDEEditor"]
  ide --> core_ide["core/ide services"]
  full --> ui["UIDesigner"]
  ui --> ui_flow["core/ui_flow"]
```

### 4. Widgets and dialogs (`eostudio/gui/widgets/`, `eostudio/gui/dialogs/`)

- **Path:** [`eostudio/gui/widgets/`](../../eostudio/gui/widgets/), [`eostudio/gui/dialogs/`](../../eostudio/gui/dialogs/).
- **Responsibility:** reusable Tkinter parts shared by editors.
- **Public interface:** `Canvas2D`, `Viewport3D` (`add_mesh`, `orbit`, `dolly`, `pan`, `project`, `render`), `TimelineWidget`, `PropertiesPanel`, `HierarchyPanel`, `LayersPanel`, `ToolBar`, `ColorPicker`; dialogs `AIChatDialog`, `ExportDialog`, `SettingsDialog`, `DesignSystemDialog`.
- **Internal structure:** one class per module; `Viewport3D` projects `core/geometry` meshes onto a Tkinter canvas.
- **Dependencies:** `tkinter`, `eostudio.core.geometry`, `eostudio.core.animation` (timeline), `eostudio.core.ai` (chat dialog).
- **Tests:** [`tests/unit/test_gui_panels.py`](../../tests/unit/test_gui_panels.py) (hierarchy and layers), [`tests/unit/test_viewport_3d.py`](../../tests/unit/test_viewport_3d.py).

### 5. Display backends (`eostudio/platform/`)

- **Path:** [`eostudio/platform/`](../../eostudio/platform/).
- **Responsibility:** draw the GUI on the host it runs on, through one abstract interface.
- **Public interface:** `DisplayBackend` (abstract: `init`, `create_window`, `poll_events`, `draw_rect`, `draw_line`, `draw_circle` and others; [`display_backend.py`](../../eostudio/platform/display_backend.py)); `PlatformDetector.detect()`, `BackendRegistry.register/get/list_backends`, `get_backend()`, `get_registry()` ([`__init__.py`](../../eostudio/platform/__init__.py)); `ResponsiveViewport` ([`responsive.py`](../../eostudio/platform/responsive.py)).
- **Internal structure:** the registry holds five factories by priority: `windows` and `linux` (`TkinterBackend`), `macos` (`MacOSBackend`, a `TkinterBackend` subclass), `eos` (`EosBackend`) and `browser` (`WebBackend`, JSON draw commands over a WebSocket on port 8765). `PlatformDetector` reads `EOS_DISPLAY`, `EOSTUDIO_WEB`, `/proc/eos` and `EOS_ROOT`. `EosBackend` wraps `EosFrameBuffer` ([`eos_display.py`](../../eostudio/platform/eos_display.py)), a `ctypes` binding to a shared library named `libeos_display`, looked up through `EOS_LIB_PATH`, a sibling `eos/build` directory and system library paths. `PWABackend` (manifest and service-worker generators) and `ElectronBackend` (starts an Electron process through `ElectronBridge`) exist as classes but are not registered.
- **Dependencies:** `tkinter`; optional `websockets`; `ctypes` and an eos build for the EoS backend; an Electron executable for the Electron backend.
- **Tests:** no behavioural test; the import check only.

```mermaid
flowchart LR
  det["PlatformDetector.detect()"] --> reg["BackendRegistry"]
  reg -->|"windows, linux"| tk["TkinterBackend"]
  reg -->|"macos"| mac["MacOSBackend"]
  reg -->|"eos"| eos["EosBackend"]
  reg -->|"browser"| web["WebBackend: WebSocket 8765"]
  eos --> fb["EosFrameBuffer (ctypes)"]
  fb -.-> lib["libeos_display from an eos build"]
  pwa["PWABackend (not registered)"]
  el["ElectronBackend (not registered)"]
```

### 6. Code generators (`eostudio/codegen/`)

- **Path:** [`eostudio/codegen/`](../../eostudio/codegen/).
- **Responsibility:** turn a design (project file, specification or board configuration dictionary) into source files, returned as a dictionary of file name to text.
- **Public interface:** `generate_code(project_file, framework, output_dir)` in [`__init__.py`](../../eostudio/codegen/__init__.py) dispatches over framework IDs such as `html`, `flutter`, `compose`, `react`, `openscad`, `mobile-*`, `desktop-*`, `webapp-*` and `database-*`. Classes: `ReactGenerator`, `ReactMotionGenerator`, `FlutterGenerator`, `ComposeGenerator`, `HTMLCSSGenerator`, `WebAppGenerator` (1,365 lines), `MobileAppGenerator`, `DesktopAppGenerator` (1,226 lines), `GTKAppGenerator`, `DotNetAppGenerator`, `WasmGenerator`, `GameEngineExporter`, `OpenSCADGenerator`, `UIKitGenerator` ([`ui_kit/component_library.py`](../../eostudio/codegen/ui_kit/component_library.py)); `DatabaseSchema` with `generate_sql`, `generate_sqlalchemy`, `generate_prisma`, `generate_django_models`, `generate_erd_ascii` ([`database.py`](../../eostudio/codegen/database.py)); `FirmwareGenerator` ([`hardware.py`](../../eostudio/codegen/hardware.py)); `DeviceTreeGenerator` with `from_board_config`, `to_dts`, `to_dtsi`, `to_overlay` ([`device_tree.py`](../../eostudio/codegen/device_tree.py)).
- **Internal structure:** one class per target, no registry. `FirmwareGenerator(board_config, target_os)` accepts `SUPPORTED_TARGETS = ("eos", "baremetal", "freertos", "zephyr", "linux")` and raises `ValueError` otherwise; it emits peripheral drivers (`generate_uart_driver`, `generate_spi_driver`, `generate_i2c_driver`, `generate_gpio_driver`, `generate_adc_driver`, `generate_pwm_driver`, `generate_timer_driver`, `generate_can_driver`, `generate_ethernet_driver`), a linker script, startup code, build files (the generated Makefile has a `flash` target that calls OpenOCD) and an OpenOCD configuration (`generate_openocd_cfg`). `DeviceTreeGenerator.from_board_config` reads `name`, `arch`, `cpu`, `clock_mhz`, `memory`, `peripherals`, `chosen` and `aliases` from a free-form dictionary.
- **Dependencies:** standard library only; `eostudio.formats.project` for `generate_code`.
- **Tests:** [`tests/unit/test_codegen.py`](../../tests/unit/test_codegen.py), [`tests/unit/test_app_generators.py`](../../tests/unit/test_app_generators.py), [`tests/unit/test_react_motion.py`](../../tests/unit/test_react_motion.py), [`tests/unit/test_compose_arrangement.py`](../../tests/unit/test_compose_arrangement.py), [`tests/unit/test_flutter_route_braces.py`](../../tests/unit/test_flutter_route_braces.py), [`tests/unit/test_device_tree_reg_cells.py`](../../tests/unit/test_device_tree_reg_cells.py). `FirmwareGenerator` has no test.

```mermaid
flowchart LR
  proj[".EoStudio project"] --> gc["generate_code(framework)"]
  gc --> app["Web, mobile, desktop: React, Flutter, Compose, HTML, WebApp, Mobile, Desktop, GTK, .NET, WASM"]
  gc --> db["database.py: SQL, SQLAlchemy, Prisma, Django"]
  gc --> cad["openscad.py, game_engine.py"]
  board["Board configuration dict"] --> fw["hardware.py FirmwareGenerator"]
  board --> dt["device_tree.py DeviceTreeGenerator"]
  fw --> fwout["Drivers, linker script, startup, Makefile or CMake, OpenOCD cfg"]
  dt --> dtout["DTS, DTSI, overlay"]
  spec["UI kit spec"] --> uik["ui_kit UIKitGenerator"]
```

### 7. Formats (`eostudio/formats/`)

- **Path:** [`eostudio/formats/`](../../eostudio/formats/).
- **Responsibility:** the project file and geometry interchange.
- **Public interface:** `EoStudioProject` (`add_component`, `add_scene`, `remove_scene`, `get_scene`, `to_dict`, `from_dict`, `save`, `load`, `export`; [`project.py`](../../eostudio/formats/project.py)); `SVGExporter`/`export_svg`, `DXFExporter`/`export_dxf`/`import_dxf`, `STLExporter`/`export_stl_ascii`/`export_stl_binary`/`import_stl`, `OBJExporter`/`export_obj`, `GLTFExporter`/`export_gltf`.
- **Internal structure:** `EoStudioProject.export` accepts `obj`, `stl`, `stl_binary`, `svg`, `gltf` and `dxf` and raises `ValueError` for anything else.
- **Dependencies:** `eostudio.core.geometry`.
- **Tests:** [`tests/unit/test_formats.py`](../../tests/unit/test_formats.py), [`tests/unit/test_format_exporters.py`](../../tests/unit/test_format_exporters.py), [`tests/unit/test_stl_import.py`](../../tests/unit/test_stl_import.py).

### 8. Plugins (`eostudio/plugins/`)

- **Path:** [`eostudio/plugins/`](../../eostudio/plugins/).
- **Responsibility:** load third-party extensions and connect EoStudio to EoSim and eOffice.
- **Public interface:** `Plugin`, `PluginManager` (`discover`, `load`, `unload`, `activate`, `deactivate`, `fire_hook`, `install_from_path`, `install_from_git`, `configure`, `export_config`, `import_config`), `PluginManifest` (`id`, `name`, `version`, `plugin_type`, `entry_point`, `dependencies`, `min_EoStudio_version`, `config_schema`), `PluginHook`, `PluginState` (`DISCOVERED`, `LOADED`, `ACTIVE`, `ERROR`, `DISABLED`), `PluginSandbox` (`validate_module`, `run_with_timeout`) in [`plugin_base.py`](../../eostudio/plugins/plugin_base.py); `PluginMarketplace` (`refresh_catalog`, `search`, `install`, `uninstall`, `check_updates`, `update`, `list_installed`) in [`marketplace.py`](../../eostudio/plugins/marketplace.py); `EoSimPlugin` and `EOfficePlugin`/`EOfficeClient`.
- **Internal structure:** default plugin directory `~/.EoStudio/plugins` (one directory per plugin with `manifest.json`). Hooks run through `PluginSandbox.run_with_timeout` with `PLUGIN_HOOK_TIMEOUT_SECONDS = 30`; a timed-out hook yields `{"error": "timeout"}` in the `fire_hook` results. `EoSimPlugin` imports the `eosim` package with `importlib` if installed and otherwise uses a built-in list of 22 platforms; its build and simulate fallbacks return `success: False`. `EOfficeClient` calls the eOffice backend at `http://localhost:3001` (`/api/health`, and `ebot_*`, document, note and sheet endpoints).
- **Dependencies:** `requests` (eOffice), optional `httpx` (marketplace catalog), optional `eosim` package, `git` for `install_from_git`.
- **Tests:** [`tests/unit/test_plugins.py`](../../tests/unit/test_plugins.py), [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) (EoSim plugin build fallback), [`tests/unit/test_enhanced_features.py`](../../tests/unit/test_enhanced_features.py) (marketplace).

```mermaid
flowchart LR
  dir["~/.EoStudio/plugins/id/manifest.json"] --> disc["PluginManager.discover()"]
  disc --> load["load and activate"]
  load --> hooks["fire_hook: PluginSandbox.run_with_timeout (30 s)"]
  hooks --> eosimp["EoSimPlugin"]
  hooks --> eofficep["EOfficePlugin"]
  eosimp -.->|"importlib"| eosim["eosim package (optional)"]
  eosimp -->|"not installed"| fallback["Built-in 22-platform list, success False"]
  eofficep -->|"HTTP"| eoffice["eOffice backend port 3001"]
  market["PluginMarketplace"] -->|"catalog URL"| catalog["Remote catalog (optional)"]
  market --> dir
```

### 9. Templates (`eostudio/templates/`)

- **Path:** [`eostudio/templates/samples.py`](../../eostudio/templates/samples.py).
- **Responsibility:** starter projects.
- **Public interface:** `BUILTIN_TEMPLATES` (`todo-app`, `mechanical-part`, `game-platformer`, `iot-dashboard`, `uno-q-dual-brain`, `simulation-pid`), `ProjectTemplate.to_project_dict`, `get_template`, `list_templates`, `create_project_from_template`.
- **Internal structure:** templates are data (`ProjectTemplate` dataclasses), as the [`skills/eostudio-create-template/SKILL.md`](../../skills/eostudio-create-template/SKILL.md) skill describes.
- **Dependencies:** standard library only.
- **Tests:** [`tests/unit/test_templates.py`](../../tests/unit/test_templates.py), [`tests/integration/test_project.py`](../../tests/integration/test_project.py).

### 10. Promo demo templates (`eostudio/promo/`)

- **Path:** [`eostudio/promo/templates/demo_template.py`](../../eostudio/promo/templates/demo_template.py).
- **Responsibility:** describe a product demo as scenes and write a Manim script.
- **Public interface:** `DemoTemplate` (`add_scene`, `total_duration`, `to_manim_script`, `to_dict`), `DemoScene`, `TypingSequence`, `UITransition`, `create_quick_demo`.
- **Dependencies:** none at import time; Manim to render the script.
- **Tests:** none; the import check only.

### 11. Developer tools (`eostudio/core/devtools/`)

- **Path:** [`eostudio/core/devtools/`](../../eostudio/core/devtools/).
- **Responsibility:** build, test and operate the user's project from inside EoStudio.
- **Public interface:**
  - [`build_system.py`](../../eostudio/core/devtools/build_system.py): `BuildSystem` (17 members: `EBUILD` and npm, yarn, pnpm, pip, poetry, uv, cargo, go, gradle, maven, cmake, make, dotnet, swift, buck, bazel), `BuildConfig`, `BuildResult` (`success`, `output`, `errors`, `warnings`, `duration_ms`, `artifacts`), `BuildDiagnostic`, `BuildTask`, `BuildSystemManager` (`detect`, `get_config`, `build`, `test`, `clean`, `run`, `install_deps`, `get_tasks`, `run_task`, `parse_errors`, `watch`).
  - [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py): `EbuildBackend` (`build_argv`, `test_argv`, `clean_argv`, `run_argv`, `configure_argv`, `build`, `test`, `clean`, `run`, `configure`, `execute`), `EbuildBackendError`.
  - [`testing.py`](../../eostudio/core/devtools/testing.py): `TestRunner` (`detect_framework`, `discover_tests`, `run_all`, `run_file`, `run_test`, `run_with_coverage`, `watch`), `TestStatus`, `TestSuite`, `CoverageResult`.
  - [`api_client.py`](../../eostudio/core/devtools/api_client.py) `APIClient` and `APICollection`; [`database_client.py`](../../eostudio/core/devtools/database_client.py) `DatabaseClient`; [`containers.py`](../../eostudio/core/devtools/containers.py) `ContainerManager`, `KubernetesManager`; [`cicd.py`](../../eostudio/core/devtools/cicd.py) `PipelineBuilder`, `BuildMonitor`; [`remote.py`](../../eostudio/core/devtools/remote.py) `RemoteConnection`, `RemoteManager`; [`profiler.py`](../../eostudio/core/devtools/profiler.py) `Profiler`; [`live_preview.py`](../../eostudio/core/devtools/live_preview.py) `LivePreviewEngine`; [`security.py`](../../eostudio/core/devtools/security.py) `SecurityScanner` (including `generate_sbom` for the user's project); [`devex.py`](../../eostudio/core/devtools/devex.py) `GitSupercharger`, `CICDIntegration`, `DockerManager`, `EnvironmentManager`, `DevExHub`.
- **Internal structure:** `_DETECTION_ORDER` checks `build.yaml` first and maps it to `EBUILD`; `BuildSystemManager` hands ebuild actions to `EbuildBackend`, which translates `BuildConfig` fields into an `ebuild` argv through the `_ACTIONS` table (`build`, `test`, `clean`, and `run` mapped to `ebuild monitor`) and raises `EbuildBackendError` for anything it cannot translate. Other systems use the `_DEFAULT_CONFIGS` commands; with no marker, detection returns `MAKE`. Process timeouts: 600 s for builds and ebuild, 300 s for tests.
- **Dependencies:** native tools and the `ebuild` executable as child processes; `requests` (API client); optional database drivers (`database` extra); Docker and `kubectl` executables.
- **Tests:** [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) (`TestEbuildBackendFailsClosed`, `TestEbuildProjectDetection`, with a stub executable), [`tests/unit/test_api_collection_roundtrip.py`](../../tests/unit/test_api_collection_roundtrip.py), [`tests/unit/test_profiler_memory.py`](../../tests/unit/test_profiler_memory.py), [`tests/unit/test_cli_test_command.py`](../../tests/unit/test_cli_test_command.py), [`tests/unit/test_go_run_file_verbose.py`](../../tests/unit/test_go_run_file_verbose.py), [`tests/unit/test_maven_test_totals.py`](../../tests/unit/test_maven_test_totals.py), [`tests/unit/test_enhanced_features.py`](../../tests/unit/test_enhanced_features.py) (live preview).

```mermaid
flowchart TB
  bsm["BuildSystemManager"] --> det["detect(): _DETECTION_ORDER"]
  det -->|"build.yaml"| eb["EBUILD"]
  det -->|"package.json, Cargo.toml, go.mod, pyproject.toml, pom.xml, CMakeLists.txt and others"| gen["16 other systems: _DEFAULT_CONFIGS"]
  det -->|"no marker"| mk["MAKE fallback"]
  eb --> ebe["EbuildBackend: _ACTIONS table and flag allowlists"]
  ebe -->|"argv"| ebuild["ebuild build, test, clean, monitor, configure (600 s)"]
  ebe -->|"untranslatable"| err["EbuildBackendError"]
  gen -->|"native command (600 s)"| native["Native tool"]
  ebuild --> res["BuildResult"]
  native --> res
  tr["TestRunner (300 s)"] --> tres["TestSuite of TestResult"]
```

### 12. IDE services (`eostudio/core/ide/`)

- **Path:** [`eostudio/core/ide/`](../../eostudio/core/ide/).
- **Responsibility:** the language, debugging, source-control, terminal and settings services behind the IDE editor.
- **Public interface:** `LanguageServer` and `LanguageServerManager`, with configurations for `pyright-langserver`, `pylsp`, `typescript-language-server` and `clangd` ([`language_server.py`](../../eostudio/core/ide/language_server.py)); `Debugger` and `DebugManager` over the Debug Adapter Protocol, using `debugpy.adapter` for Python and `js-debug-adapter` for Node ([`debugger.py`](../../eostudio/core/ide/debugger.py)); `GitIntegration` and `GitError` ([`git_integration.py`](../../eostudio/core/ide/git_integration.py)); `TerminalManager`, `TerminalSession`, `TerminalEmulator`, `AnsiParser`, `CommandHistory` ([`terminal.py`](../../eostudio/core/ide/terminal.py)); `SyntaxHighlighter` ([`syntax.py`](../../eostudio/core/ide/syntax.py), 3,867 lines of language and theme tables); `ConfigManager`, `ConfigScope`, `SecretsManager` ([`config_manager.py`](../../eostudio/core/ide/config_manager.py)); `ProjectManager` ([`project_manager.py`](../../eostudio/core/ide/project_manager.py)); `ExtensionManager` and `ExtensionRegistry` (`_DEFAULT_REGISTRY_URL`; [`extensions.py`](../../eostudio/core/ide/extensions.py)); `SmartDiff` ([`smart_diff.py`](../../eostudio/core/ide/smart_diff.py)); `CodeIntelligence` ([`code_intelligence.py`](../../eostudio/core/ide/code_intelligence.py)); `CloudSync` and `SecureStorage` ([`cloud.py`](../../eostudio/core/ide/cloud.py)).
- **Internal structure:** language servers and debug adapters run as child processes speaking JSON-RPC (`LSPMessage`, `DAPMessage`); Git runs as `git` child processes with a 120 s timeout; settings and history live under `~/.eostudio/`.
- **Dependencies:** external language servers, debug adapters and `git`; optional `keyring` and `httpx` (`cloud` extra).
- **Tests:** [`tests/unit/test_git_blame_repeated_commit.py`](../../tests/unit/test_git_blame_repeated_commit.py), [`tests/unit/test_smart_diff_hunks.py`](../../tests/unit/test_smart_diff_hunks.py). The language server, debugger, terminal and configuration modules have no behavioural test.

```mermaid
flowchart LR
  ide["IDEEditor"] --> ls["LanguageServerManager"]
  ls -->|"JSON-RPC stdio"| lsp["pyright, pylsp, typescript-language-server, clangd"]
  ide --> dbg["DebugManager"]
  dbg -->|"DAP"| dap["debugpy.adapter, js-debug-adapter"]
  ide --> git["GitIntegration: git (120 s)"]
  ide --> term["TerminalManager"]
  ide --> syn["SyntaxHighlighter"]
  ide --> cfg["ConfigManager and SecretsManager: ~/.eostudio, keyring"]
  ide --> ext["ExtensionManager: registry URL"]
  ide --> sync["CloudSync: settings endpoint (optional)"]
```

### 13. AI assistance (`eostudio/core/ai/`)

- **Path:** [`eostudio/core/ai/`](../../eostudio/core/ai/).
- **Responsibility:** optional language-model features for design and code.
- **Public interface:** `LLMClient`, `LLMConfig`, `sanitize_input`, `check_pii` ([`llm_client.py`](../../eostudio/core/ai/llm_client.py)); `MultiModelRouter`, `RouterConfig`, `ModelProfile`, `TaskType`, `get_router` ([`multi_model_router.py`](../../eostudio/core/ai/multi_model_router.py)); `AIOrchestrator` with `ToolRegistry`, `ConversationMemory`, `SelfHealingEngine`, `CodebaseRAG` ([`orchestrator.py`](../../eostudio/core/ai/orchestrator.py)); `AgenticCoder` ([`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py)); `AgenticAILoop` and `AgentState` ([`agent_loop.py`](../../eostudio/core/ai/agent_loop.py)); `AITestAgent`, `TestGenerator`, `CodeReviewer`, `DocGenerator`, `CodeQualityChecker`, `InlineCompletionEngine`, `WorkspaceIntelligence`, `VoiceToCode`, `ChatPanel`, `SmartChat`, `DesignAgent`, `AIDesignGenerator`, `AIDesignGeneratorPro`, `AISimulator`, `CodeAssistant`, `KidsTutor`.
- **Internal structure:** `LLMClient` reads `EOSTUDIO_LLM_PROVIDER` and `EOSTUDIO_LLM_ENDPOINT` (default provider `ollama` at `http://localhost:11434`); its `chat` method raises `NotImplementedError` and `is_available` returns `False`, so callers must subclass or mock it. `MultiModelRouter` holds model profiles (`gpt-4.1`, `gpt-4.1-mini`, `gpt-4.1-nano`, `gemini-2.5-flash` through an OpenAI-compatible endpoint, `llama3` on Ollama) and calls Ollama with `httpx` (60 s timeout). `AgenticCoder` follows planner, executor, verifier and committer steps: it writes and edits files in a workspace, runs the project's tests (120 s), and commits with `git` when `auto_commit` is set (`EoStudio agent --auto-commit`). Results are `AgentResult` and `AgentIteration` objects held in memory.
- **Dependencies:** optional extras `ai` (`httpx`, `tiktoken`, `openai`), `ai-full` (`anthropic`), `ai-local`; `git` for commits.
- **Tests:** [`tests/unit/test_ai.py`](../../tests/unit/test_ai.py), [`tests/unit/test_enhanced_features.py`](../../tests/unit/test_enhanced_features.py) (`AgenticCoder`, inline completion, router, voice, workspace intelligence), [`tests/unit/test_code_quality.py`](../../tests/unit/test_code_quality.py), [`tests/unit/test_code_quality_return_type.py`](../../tests/unit/test_code_quality_return_type.py).

```mermaid
flowchart TB
  cmds["CLI: ask, ai, agent, query, complete, voice; GUI chat"] --> router["MultiModelRouter"]
  cmds --> client["LLMClient (abstract chat)"]
  router -->|"httpx"| ollama["Ollama localhost:11434"]
  router -.->|"openai SDK, optional"| cloud["OpenAI or compatible endpoint"]
  agent["AgenticCoder"] --> router
  agent --> plan["plan subtasks"]
  plan --> exec["create or edit files in workspace"]
  exec --> verify["run project tests (120 s)"]
  verify --> commit["git commit when auto_commit"]
  orch["AIOrchestrator"] --> tools["ToolRegistry"]
  orch --> rag["CodebaseRAG"]
```

### 14. Collaboration (`eostudio/core/collaboration/`)

- **Path:** [`eostudio/core/collaboration/`](../../eostudio/core/collaboration/).
- **Responsibility:** multi-user editing primitives.
- **Public interface:** `OTEngine`, `Operation`, `ChangeSet`, `CollabSession`, `CollabSessionManager`, `get_session_manager` ([`realtime_collab.py`](../../eostudio/core/collaboration/realtime_collab.py)); `CRDTDocument`, `CRDTOperation` ([`crdt.py`](../../eostudio/core/collaboration/crdt.py)); `PresenceManager`; `CommentManager`; `CollabServer` (in-memory session table; `start()` sets a flag).
- **Dependencies:** standard library.
- **Tests:** [`tests/unit/test_ot_delete_overlap.py`](../../tests/unit/test_ot_delete_overlap.py), [`tests/unit/test_enhanced_features.py`](../../tests/unit/test_enhanced_features.py).

### 15. Simulation (`eostudio/core/simulation/`)

- **Path:** [`eostudio/core/simulation/`](../../eostudio/core/simulation/).
- **Responsibility:** in-process block-diagram simulation for the simulation editor; the hand-off point to EoSim.
- **Public interface:** `SimulationModel` (`add_block`, `connect`, `run`, `from_dict`), `Signal`, `SourceBlock`, `GainBlock`, `SumBlock`, `PIDBlock`, `ScopeBlock` ([`engine.py`](../../eostudio/core/simulation/engine.py)); `EoSimBridge` (`connect`, `disconnect`, `is_connected`, and `run_simulation`, which raises `NotImplementedError`; [`eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py)).
- **Tests:** [`tests/unit/test_simulation.py`](../../tests/unit/test_simulation.py) (engine only).

### 16. UI flow and design system (`eostudio/core/ui_flow/`)

- **Path:** [`eostudio/core/ui_flow/`](../../eostudio/core/ui_flow/).
- **Public interface:** `DesignTokenSet`, `ColorToken`, `TypographyToken`, `SpacingToken`, `ShadowToken` ([`design_tokens.py`](../../eostudio/core/ui_flow/design_tokens.py)); `DesignSystem` (`export_css`, `export_tailwind_config`, `export_style_dictionary`, `save_json`, `load_json`); `AutoLayout` (`compute_layout`, `to_css`); `ResponsiveConfig` (`generate_media_queries`); `VariantSet`, `ComponentVariant`, `StateOverride`.
- **Dependencies:** standard library.
- **Tests:** [`tests/unit/test_design_system.py`](../../tests/unit/test_design_system.py), [`tests/unit/test_auto_layout_space_gap.py`](../../tests/unit/test_auto_layout_space_gap.py), [`tests/unit/test_variants.py`](../../tests/unit/test_variants.py), [`tests/integration/test_e2e_workflow.py`](../../tests/integration/test_e2e_workflow.py).

### 17. Animation (`eostudio/core/animation/`)

- **Path:** [`eostudio/core/animation/`](../../eostudio/core/animation/).
- **Public interface:** `KeyframeTrack`, `Keyframe`, `EasingFunction`, `cubic_bezier`, `interpolate` ([`keyframe.py`](../../eostudio/core/animation/keyframe.py)); `SpringConfig`, `SpringSimulator`, `MultiSpringSimulator`; `AnimationTimeline`, `AnimationClip` (`stagger`, `sequence`, `play`, `seek`); `AnimationPreset`, `get_preset`, `list_presets`.
- **Tests:** [`tests/unit/test_animation.py`](../../tests/unit/test_animation.py), [`tests/unit/test_react_motion.py`](../../tests/unit/test_react_motion.py).

### 18. Prototyping (`eostudio/core/prototyping/`)

- **Path:** [`eostudio/core/prototyping/`](../../eostudio/core/prototyping/).
- **Public interface:** `StateMachine` (`add_state`, `add_transition`, `send_event`), `InteractionManager`, `GestureRecognizer` (`generate_js_handler`), `ScreenTransition` (`get_css_animation`, `generate_framer_motion_props`), `PrototypePlayer` (`export_html`, `export_gif_frames`).
- **Tests:** [`tests/unit/test_prototyping.py`](../../tests/unit/test_prototyping.py), [`tests/integration/test_e2e_workflow.py`](../../tests/integration/test_e2e_workflow.py).

### 19. Geometry (`eostudio/core/geometry/`)

- **Path:** [`eostudio/core/geometry/`](../../eostudio/core/geometry/).
- **Public interface:** `Vec2`, `Vec3`, `Vec4`, `Matrix4`, `BoundingBox`, `Face`, `Mesh`, `create_cube`, `create_sphere`, `create_cylinder`, `create_cone`, `create_torus` ([`primitives.py`](../../eostudio/core/geometry/primitives.py)); `Quaternion`, `Transform` ([`transforms.py`](../../eostudio/core/geometry/transforms.py)); `BezierCurve`, `BSplineCurve` ([`curves.py`](../../eostudio/core/geometry/curves.py)).
- **Tests:** [`tests/unit/test_geometry.py`](../../tests/unit/test_geometry.py), [`tests/unit/test_transform_rotation.py`](../../tests/unit/test_transform_rotation.py).

### 20. UML (`eostudio/core/uml/`)

- **Path:** [`eostudio/core/uml/`](../../eostudio/core/uml/).
- **Public interface:** `ClassDiagram`, `UMLClass`, `UMLRelation` ([`diagrams.py`](../../eostudio/core/uml/diagrams.py)); `UMLCodeGen` with `generate_python`, `generate_java`, `generate_kotlin`, `generate_typescript`, `generate_cpp`, `generate_csharp` ([`code_gen.py`](../../eostudio/core/uml/code_gen.py)).
- **Tests:** [`tests/unit/test_uml_diagram_roundtrip.py`](../../tests/unit/test_uml_diagram_roundtrip.py).

### 21. Specifications (`eostudio/core/specs/`)

- **Path:** [`eostudio/core/specs/`](../../eostudio/core/specs/).
- **Public interface:** `SpecEngine` (`generate_full_spec`, `generate_requirements`, `generate_design_spec`, `generate_tech_spec`, `generate_task_breakdown`, `validate_spec`, `refine_spec`, `export_markdown`); `Requirement`, `AcceptanceCriteria`, `DesignSpec`, `TechSpec`, `TaskBreakdown`, `Task`.
- **Tests:** none; the import check only.

### 22. Scaffolding (`eostudio/core/scaffold/`)

- **Path:** [`eostudio/core/scaffold/`](../../eostudio/core/scaffold/).
- **Public interface:** `Scaffolder` (`create`, `render_template`, `post_scaffold`, `list_templates`, `create_custom_template`); `TemplateRegistry` with 40 `ProjectTemplate` entries in [`templates.py`](../../eostudio/core/scaffold/templates.py).
- **Tests:** none; the import check only.

### 23. Deployment helpers (`eostudio/core/deploy/`)

- **Path:** [`eostudio/core/deploy/deployer.py`](../../eostudio/core/deploy/deployer.py).
- **Public interface:** `Deployer` (`deploy`, `deploy_all`, `write_files`, `validate_env`), `DeployTarget` (`docker`, `vercel`, `netlify`, `github_pages`, `fly_io`, `railway`), `DeployConfig`, `DeployResult`.
- **Tests:** none; the import check only.

### 24. Video (`eostudio/core/video/`)

- **Path:** [`eostudio/core/video/`](../../eostudio/core/video/).
- **Responsibility:** compose, record and export product and release videos.
- **Public interface:** `VideoCompositor` and `Layer` ([`compositor.py`](../../eostudio/core/video/compositor.py)); `ScreenRecorder` ([`recorder.py`](../../eostudio/core/video/recorder.py)); `VideoExporter` (`export_mp4`, `export_gif`, `export_webm`, `generate_command`; [`export.py`](../../eostudio/core/video/export.py)); `PromoTemplate`, `get_template` ([`promo_templates.py`](../../eostudio/core/video/promo_templates.py)); `ChangelogParser` (`get_version_tags`, `parse_between_tags`) and `ReleaseVideoGenerator` (`generate_manim_script`, `generate_narration_script`, `render_video`, `generate_narration`, `combine_video_audio`, `generate_manifest`; [`release_video.py`](../../eostudio/core/video/release_video.py)).
- **Internal structure:** the release video reads Git tags and the changelog, writes a Manim script, narrates with `edge_tts` when installed and combines audio and video with `ffmpeg`.
- **Dependencies:** `ffmpeg`, Manim, optional `edge-tts` (`video` extra).
- **Tests:** [`tests/unit/test_video.py`](../../tests/unit/test_video.py), [`tests/unit/test_compositor_layer_ids.py`](../../tests/unit/test_compositor_layer_ids.py), [`tests/unit/test_gif_export_loop.py`](../../tests/unit/test_gif_export_loop.py), [`tests/integration/test_release_video.py`](../../tests/integration/test_release_video.py).

```mermaid
flowchart LR
  tags["Git tags and CHANGELOG.md"] --> parser["ChangelogParser"]
  parser --> rvg["ReleaseVideoGenerator"]
  rvg --> manim["Manim script and render"]
  rvg --> tts["edge_tts narration (optional)"]
  manim --> ff["ffmpeg combine"]
  tts --> ff
  comp["VideoCompositor and PromoTemplate"] --> exp["VideoExporter: MP4, GIF, WebM"]
  rec["ScreenRecorder"] --> comp
```

### 25. Dashboards (`eostudio/core/ui/`)

- **Path:** [`eostudio/core/ui/dashboard.py`](../../eostudio/core/ui/dashboard.py).
- **Public interface:** `TerminalDashboard` (`render`), `CommandPalette`, `compute_project_health`, `ProjectHealth`, `WebDashboard` (`start`, default port 7777).
- **Tests:** none; the import check only. No CLI command starts `WebDashboard` (see the compose gap in [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md#gaps)).

### 26. Enterprise authentication model (`eostudio/core/enterprise/`)

- **Path:** [`eostudio/core/enterprise/auth.py`](../../eostudio/core/enterprise/auth.py).
- **Public interface:** `AuthManager` (`login`, `login_oauth`, `logout`, `validate_session`, `has_permission`, `create_user`, `get_audit_log`, `log_audit`), `AuthProvider` (`LOCAL`, `OAUTH2`, `SAML`, `OIDC`, `LDAP`), `Permission`, `UserSession`, `AuditEntry`.
- **Internal structure:** an in-memory user table (`_users`) and audit list; no CLI command or GUI path calls it.
- **Tests:** none; the import check only.

### 27. Security scanning for user code (`eostudio/core/security/`)

- **Path:** [`eostudio/core/security/hardening.py`](../../eostudio/core/security/hardening.py).
- **Public interface:** `SecurityScanner` (`scan`, `scan_file`, `scan_dependencies`, `generate_html_report`), `Vulnerability`, `VulnSeverity`, `SecurityReport`. A second scanner with SBOM and licence helpers, `SecurityScanner` in [`core/devtools/security.py`](../../eostudio/core/devtools/security.py), backs `EoStudio security`.
- **Responsibility:** a feature offered to users for their own projects; it is not a control on EoStudio itself.
- **Tests:** [`tests/unit/test_security_hardening.py`](../../tests/unit/test_security_hardening.py).

### 28. Test suite (`tests/`)

- **Path:** [`tests/unit/`](../../tests/unit/) (40 test modules), [`tests/integration/`](../../tests/integration/) (3), [`tests/functional/`](../../tests/functional/) (1), [`tests/simulation/`](../../tests/simulation/) (1), [`tests/performance/README.md`](../../tests/performance/README.md).
- **Responsibility:** component tests run by `ci.yml` (`python -m pytest tests/`) and by [`run_all_tests.py`](../../run_all_tests.py) (`unittest` discovery).
- **Internal structure:** per-module unit tests (mapped in each subsection above); [`tests/unit/test_all_modules_import.py`](../../tests/unit/test_all_modules_import.py) imports every module under `eostudio/`. [`tests/functional/test_functional_e2e.py`](../../tests/functional/test_functional_e2e.py) and [`tests/simulation/test_emulation_simulation.py`](../../tests/simulation/test_emulation_simulation.py) assert constants or time a no-op statement, and import no `eostudio` module. [`tests/performance/README.md`](../../tests/performance/README.md) records that the directory is empty on purpose and that this is a gap, not a pass.
- **Dependencies:** `pytest`, `pytest-cov`; coverage settings in [`.coveragerc`](../../.coveragerc) (`fail_under = 35`, described there as a ratchet) and [`codecov.yml`](../../codecov.yml).

### 29. Documentation collection (`docs/`)

- **Path:** [`docs/`](../): user guides ([`getting-started.md`](../getting-started.md), [`editors-guide.md`](../editors-guide.md), [`codegen-guide.md`](../codegen-guide.md), [`ai-guide.md`](../ai-guide.md), [`plugin-guide.md`](../plugin-guide.md), [`integration-guide.md`](../integration-guide.md), [`api-reference.md`](../api-reference.md), [`release-video-guide.md`](../release-video-guide.md)); the legacy [`architecture.md`](../architecture.md); [`agent-skills-catalog.md`](../agent-skills-catalog.md); a talk draft ([`kicon-asia-2026-talk-proposal.md`](../kicon-asia-2026-talk-proposal.md)); the book ([`docs/book/book.md`](../book/book.md), built to PDF by `book-build.yml`); the Wiki snapshot ([`docs/wiki/`](../wiki/)); the product page ([`docs/site/`](../site/), deployed by `deploy-pages.yml`); this set.
- **Responsibility:** component documentation (register F12 lists "component docs").
- **Internal structure:** [`mkdocs.yml`](../../mkdocs.yml) declares `docs_dir: docs` with the Material theme; no workflow runs MkDocs. Each design-relevant document is reconciled in [README.md](README.md#repository-local-adrs-and-design-documents).

### 30. CI workflows (`.github/workflows/`)

- **Path:** [`.github/workflows/`](../../.github/workflows/) (13 files) and [`.github/PULL_REQUEST_TEMPLATE.md`](../../.github/PULL_REQUEST_TEMPLATE.md).
- **Responsibility:** lint, test, scan, release, book, video and Pages builds. Jobs, triggers and allowlist status: [EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow).

### 31. Agent skills (`skills/`)

- **Path:** [`skills/eostudio-create-template/SKILL.md`](../../skills/eostudio-create-template/SKILL.md), [`skills/eostudio-ebuild/SKILL.md`](../../skills/eostudio-ebuild/SKILL.md), [`skills/eostudio-kicad/`](../../skills/eostudio-kicad/) (`SKILL.md`, [`scripts/sch_inventory.py`](../../skills/eostudio-kicad/scripts/sch_inventory.py), [`references/kicad-sch-api.md`](../../skills/eostudio-kicad/references/kicad-sch-api.md)).
- **Responsibility:** tell an agent how to create a project from a template, how to build through `EbuildBackend`, and how to read a KiCad schematic as data. `sch_inventory.py` parses a `.kicad_sch` S-expression file and prints one line (or JSON) per symbol; it exits 2 when it cannot parse the file.
- **Internal structure:** frontmatter plus capability text per [`docs/agent-skills-catalog.md`](../agent-skills-catalog.md), which presents itself as the org-wide skills format contract.
- **Tests:** none.

### 32. Agent process documents (`.ai/` and root files)

- **Path:** [`.ai/`](../../.ai/) (role briefs: architect, backend, docs, frontend, performance, planner, release, reviewer, security, testing) and the root files listed in the component table.
- **Responsibility:** working rules for engineering agents. [`AGENTS.md`](../../AGENTS.md) says "The implementer must not act as the approving reviewer" and that EoStudio drives EmbeddedOS builds through `ebuild`; [`.ai/reviewer.md`](../../.ai/reviewer.md) and [`.ai/release.md`](../../.ai/release.md) list "Approve your own work" under "Never"; [`VERIFY.md`](../../VERIFY.md) defines `PASS`, `FAIL`, `NOT RUN` and `UNKNOWN`; [`TASKS.md`](../../TASKS.md) is the task ledger (no active tasks at e99e637). Several files carry the marker `generated: eos-ai-scaffold`.
- **Tests:** not applicable (documents).

### 33. Enterprise deployment (`enterprise/`)

- **Path:** [`enterprise/docker/Dockerfile`](../../enterprise/docker/Dockerfile) (`python:3.12-slim`, default command `launch`), [`enterprise/docker/docker-compose.yml`](../../enterprise/docker/docker-compose.yml), [`enterprise/helm/Chart.yaml`](../../enterprise/helm/Chart.yaml) (chart `eos-eostudio` 1.0.0), [`enterprise/helm/values.yaml`](../../enterprise/helm/values.yaml) (image `embeddedos/eostudio:enterprise-latest`, autoscaling settings), [`enterprise/docs/deployment-guide.md`](../../enterprise/docs/deployment-guide.md).
- **Responsibility:** package EoStudio as a hosted service on Docker or Kubernetes. No workflow builds or tests these files.

### 34. Container build (`Dockerfile`, `docker-compose.yml`)

- **Path:** [`Dockerfile`](../../Dockerfile) (`python:3.11-slim`, installs `.[all]`, `EXPOSE 7777`, default command prints CLI help), [`docker-compose.yml`](../../docker-compose.yml) (service image `eostudio:3.1.0` running a `dashboard` subcommand; `ollama/ollama:latest` under profile `offline`).
- **Responsibility:** local container use. `release.yml` passes `build_docker: false` to the orchestrator.

### 35. Promotional media and scripts (`promo/`)

- **Path:** [`promo/`](../../promo/): Python scripts for narration, voice cloning and Manim scenes (for example [`promo/promo_scene.py`](../../promo/promo_scene.py), rendered by `video-build.yml`), with 651 tracked files in total, about 98 MB, mostly under `promo/media/` and the `promo/narrated*` directories.
- **Responsibility:** marketing media; not part of the package.

### 36. Examples (`examples/`)

- **Path:** [`examples/README.md`](../../examples/README.md).
- **Responsibility:** names five example projects (`todo-app`, `mechanical-part`, `game-platformer`, `iot-dashboard`, `simulation-pid`) to be created with `EoStudio new --template`; the directory holds no project files, and the projects come from `BUILTIN_TEMPLATES`.

### 37. Packaging and repository metadata

- **Path:** [`pyproject.toml`](../../pyproject.toml) (package `EoStudio` 3.1.0, setuptools, console script, extras), [`eostudio/__init__.py`](../../eostudio/__init__.py) (`__version__ = "3.1.0"`), [`CITATION.cff`](../../CITATION.cff) (`version: "3.0.0"`), [`run_all_tests.py`](../../run_all_tests.py), [`.coveragerc`](../../.coveragerc), [`codecov.yml`](../../codecov.yml), [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt).
- **Responsibility:** package definition and repository metadata. Version strings disagree (`3.1.0` in `pyproject.toml`, `eostudio/__init__.py` and the `Dockerfile` label; `3.0.0` in `CITATION.cff`), which EI35 covers.

## Extension points

| Extension point | Path | Mechanism |
| --- | --- | --- |
| Plugins | [`eostudio/plugins/plugin_base.py`](../../eostudio/plugins/plugin_base.py) | `PluginManager.discover()` reads `manifest.json` under `~/.EoStudio/plugins/<id>/`; a plugin subclasses `Plugin` and handles `PluginHook` events: `on_design_change`, `on_export`, `on_build`, `on_simulate`, `on_save`, `on_load`, `pre_codegen`, `post_codegen`, `on_error` |
| Plugin marketplace | [`eostudio/plugins/marketplace.py`](../../eostudio/plugins/marketplace.py) | `PluginMarketplace` model used by `EoStudio plugin search/install/list/update/uninstall` |
| IDE extensions | [`eostudio/core/ide/extensions.py`](../../eostudio/core/ide/extensions.py) | `ExtensionRegistry` and `ExtensionManager` (`install`, `resolve_dependencies`, `semver_compare`) |
| Display backends | [`eostudio/platform/__init__.py`](../../eostudio/platform/__init__.py) | `BackendRegistry.register(platform_id, factory, priority)`; built-ins: `windows`, `linux`, `macos`, `eos`, `browser` |
| Build systems | [`eostudio/core/devtools/build_system.py`](../../eostudio/core/devtools/build_system.py) | `BuildSystem` enum, `_DETECTION_ORDER` and `_DEFAULT_CONFIGS`; not a plug-in API |
| Code generators | [`eostudio/codegen/`](../../eostudio/codegen/) | One class per target; `generate_code` dispatch; no registry |
| Templates | [`eostudio/templates/samples.py`](../../eostudio/templates/samples.py), [`eostudio/core/scaffold/templates.py`](../../eostudio/core/scaffold/templates.py) | Add a `ProjectTemplate` to `BUILTIN_TEMPLATES`; `TemplateRegistry.register` |
| Agent skills | [`skills/`](../../skills/) | A new `skills/<name>/SKILL.md` per [`docs/agent-skills-catalog.md`](../agent-skills-catalog.md) |

## Current state

- `BuildSystemManager` lists 17 build systems. `build.yaml` is matched first and routed to `EbuildBackend`; when no marker matches, detection returns `MAKE` (`detect()` in [`build_system.py`](../../eostudio/core/devtools/build_system.py)). This is the "parallel dispatcher" that EI21 migrates.
- `EbuildBackend` is covered by [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py), which runs a stub executable, not a real ebuild.
- The hardware editor offers schematic, PCB, board configuration and BOM views with CSV export. `FirmwareGenerator` and `DeviceTreeGenerator` produce firmware project files and device trees from a board configuration dictionary. There is no link to the hardware repository's validation workspace and no draft or approval label in the output.
- `EditorManager.open_editor()` records the editor's module path and a state string; `eostudio/gui/app.py` does not import the editor modules. Six of the 13 editors are placeholder frames. Whether `EoStudio launch` opens a working editor is not verified.
- `EoSimBridge.run_simulation` raises `NotImplementedError`; `EoSimPlugin` uses the `eosim` package when it is installed.
- 18 of the 27 code subsystems under `eostudio/` (rows 1 to 27) have at least one behavioural test that imports them (subsections above); the other nine have only the import check.

## Target state (v10.2.1)

- **EP0 UI adapter.** EoStudio is an adapter over ebuild planes EP1 to EP4, not a second build engine ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) decision 4). `EbuildBackend` becomes the EC05 consumer with a conformance fixture (architecture.md section 3).
- **Dispatcher boundary (EI21).** Embedded targets go only through ebuild adapters; generic web and mobile builds are a documented exception; no silent fallback.
- **PhysicalAI-CAD workspace (EI25, proposed).** New component: draft circuit, schematic and BOM editing with explicit units and unknown component facts flagged; drafts go to the hardware-owned validation workspace; no protected output or cache restore from a draft; UI state labels draft, validation blocked, build verified, physical verified and released.
- **Draft, validation and generation boundary (EI07).** Read-only local draft and remix; no hidden remote execution; EoStudio routes embedded builds through ebuild adapters.
- **EC13 bridge (EB:B10, EI07).** New component producing the web, local and worker bridge for the proposed Web Lab. Architecture.md section 14 gives the EoStudio module map as "workspace / PhysicalAI-CAD editor and preview (proposed) / local bridge client"; section 7 describes the local bridge (loopback authentication, origin allowlist, narrow project scope).
- **Native project files stay authoritative** ([ADR-202](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-202-product-envelope-references-native-project-files.md)): detection is read-only and overlays are opt-in.
- **Engineering plane only** ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) decision 3): no EoStudio component appears on a deployed device.
- **Engineering agents** (register V1034): agent work logs and branch ownership, independent CI artifacts, no self-approval or production signing.

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Build dispatcher runs 16 non-ebuild build systems itself and falls back to Make; no documented generic-build exception | `BuildSystem` enum and `detect()` in [`build_system.py`](../../eostudio/core/devtools/build_system.py) | EI21 ([eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140)) |
| No PhysicalAI-CAD workspace; the hardware editor has no hand-off to the validation workspace and no state labels | [`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py) | EI25 ([EoStudio#152](https://github.com/embeddedos-org/EoStudio/issues/152)) |
| The design does not say whether EoStudio's firmware-project and device-tree generators are draft output or protected output under ADR-205; their output carries no draft label, and the generated Makefile carries a `flash` target | [`codegen/hardware.py`](../../eostudio/codegen/hardware.py), [`codegen/device_tree.py`](../../eostudio/codegen/device_tree.py); ADR-205 decision 1; end-to-end flow stage 3 names generated board files, headers and HSI bindings as protected outputs | EI07 ([EoStudio#149](https://github.com/embeddedos-org/EoStudio/issues/149)) |
| The firmware and device-tree generators take a free-form board dictionary, not the EC04 hardware/software interface, and overlap register L02 (device tree manager, owner eos) and the BSP/HAL cluster; the contract index gives EoStudio no EC04 role | `FirmwareGenerator`, `DeviceTreeGenerator.from_board_config`; contract index EC04 consumers "eos (HAL/drivers); EoSim"; diagram 09 node HSI | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| The EoS display backend (`EosBackend`, `EosFrameBuffer` over `libeos_display`) runs the EoStudio GUI on an EoS system; ADR-201 decision 3 says engineering planes never appear on a deployed device, and the design gives this backend no layer, zone or contract | [`eos_backend.py`](../../eostudio/platform/eos_backend.py), [`eos_display.py`](../../eostudio/platform/eos_display.py), `PlatformDetector` in [`__init__.py`](../../eostudio/platform/__init__.py); legacy [`docs/architecture.md`](../architecture.md) "Platform Support" row "EoS" | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| The AI subsystem (coding agents, orchestrator, model router) has no home in the component catalog beyond register V1034; the Agent/MCP cluster belongs to eVera and eFlow, and register AO05 (agent and worker isolation) names eSec/platform only | [`eostudio/core/ai/`](../../eostudio/core/ai/); catalog row "Agent/MCP"; register V1034, AO05 | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| Agent skills and the org-wide skills format contract live in this repository with no home in the v10.2.1 design | [`skills/`](../../skills/), [`docs/agent-skills-catalog.md`](../agent-skills-catalog.md); no skills entry in the component catalog, the register or architecture.md | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| Hosted and enterprise surfaces (Helm chart, enterprise image, `AuthManager` with OAuth2, SAML, OIDC and LDAP providers) have no placement; identity belongs to eSec (ADR-207 decision 8, register K02) and EI30 does not list EoStudio | [`enterprise/`](../../enterprise/), [`eostudio/core/enterprise/auth.py`](../../eostudio/core/enterprise/auth.py); EI30 owner list | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| `EbuildBackend` has no conformance fixture against a real ebuild | [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) uses a stub executable; architecture.md section 3 EP0 row | [EoStudio#153](https://github.com/embeddedos-org/EoStudio/issues/153) |
| EoSim integration is a stub with a built-in platform list | [`eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py), [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) | [EoStudio#44](https://github.com/embeddedos-org/EoStudio/issues/44) |
| Legacy architecture document names core engines that do not exist | [`docs/architecture.md`](../architecture.md) "System Overview" and "Module Relationships"; no `rendering`, `physics`, `cad`, `image` or `game` package under [`eostudio/core/`](../../eostudio/core/) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| README says `EoStudio launch` starts the GUI on an editor; the app records the editor's module path without importing it, and six editors are placeholders (not verified end to end) | [`README.md`](../../README.md) "What it does"; `EditorManager` in [`eostudio/gui/app.py`](../../eostudio/gui/app.py); [`modeler_3d.py`](../../eostudio/gui/editors/modeler_3d.py) | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) (step "Keep README claims consistent with evidence") |
