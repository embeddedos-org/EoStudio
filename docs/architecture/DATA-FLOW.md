# EoStudio: Data flow

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Data objects and formats

| Data object | Format | Producer, consumer | Cross-repository contract | Path |
| --- | --- | --- | --- | --- |
| Project file | `.EoStudio` JSON: `name`, `project_name`, `version`, `author`, `created`, `modified`, `scenes`, `active_scene`, `components`, `metadata`, `settings` | EoStudio, EoStudio | None; repository-local, no schema ID | [`eostudio/formats/project.py`](../../eostudio/formats/project.py) |
| Exported geometry and drawings | SVG, DXF, STL (ASCII and binary), OBJ, glTF | EoStudio, external tools | None | [`eostudio/formats/`](../../eostudio/formats/) |
| Imported geometry | STL, DXF | external tools, EoStudio | None | `import_stl` in [`stl.py`](../../eostudio/formats/stl.py), `import_dxf` in [`dxf.py`](../../eostudio/formats/dxf.py) |
| Generated source | Dictionaries of file name to text (React, Flutter, firmware projects, device trees and others) | EoStudio generators, the user | None | [`eostudio/codegen/`](../../eostudio/codegen/) |
| Hardware design data | Schematic, PCB, board configuration and BOM held in the hardware editor; BOM exported as CSV | EoStudio, the user | None today; target EC01 and EC03 (EI25) | [`eostudio/gui/editors/hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py) |
| Build request | `BuildConfig` (system, build, test, clean and run commands, environment) | `BuildSystemManager` | — | [`build_system.py`](../../eostudio/core/devtools/build_system.py) |
| ebuild invocation | argv list `ebuild <verb> [allowed flags]` | `EbuildBackend`, ebuild | EC05 (consumer); no schema exists (`current_schema_ref` is "none" in the contract index) | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) |
| Build result | `BuildResult` (`success`, `output`, `errors`, `warnings`, `duration_ms`, `artifacts`) derived from exit status, text scanning for "error" and "warning", and file listings of `dist`, `build`, `target`, `out`, `bin` | `BuildSystemManager` and `EbuildBackend`, the CLI and GUI | Not EC05 or EC06 | [`build_system.py`](../../eostudio/core/devtools/build_system.py), [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) |
| Plugin manifest and hook data | `manifest.json`; hook payloads as dictionaries | plugin authors, `PluginManager` | None | [`plugin_base.py`](../../eostudio/plugins/plugin_base.py) |
| Web canvas stream | JSON draw commands out, JSON input events in, over WebSocket | `WebBackend`, browser client | Not EC13 | [`web_backend.py`](../../eostudio/platform/web_backend.py) |
| AI prompts and responses | Provider APIs (OpenAI, Anthropic, Ollama) through optional extras | EoStudio, model backend | None | [`llm_client.py`](../../eostudio/core/ai/llm_client.py), [`multi_model_router.py`](../../eostudio/core/ai/multi_model_router.py) |
| eOffice requests | HTTP to `http://localhost:3001` by default | `EOfficePlugin`, eOffice backend | None in the contract index | [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py) |
| Board configuration | Python dictionary with `name`, `arch`, `cpu`, `clock_mhz`, `memory`, `peripherals`, `chosen`, `aliases` | hardware editor, `FirmwareGenerator` and `DeviceTreeGenerator` | None; not EC04 (gap in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) | `from_board_config` in [`device_tree.py`](../../eostudio/codegen/device_tree.py), [`hardware.py`](../../eostudio/codegen/hardware.py) |
| BOM export | CSV written through a save dialog | hardware editor, the user | None | `_ecsv` in [`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py) |
| Simulation hook result | Dictionary with `success`, `platform`, `duration_ms`, `log`, `metrics`, `errors` | `EoSimPlugin`, hardware and simulation editors | None | `_on_simulate` in [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) |
| Test results | `TestSuite` of `TestResult` (`TestStatus`: passed, failed, error, skipped, running, pending) | `TestRunner`, the `test` command | Not EC06 | [`testing.py`](../../eostudio/core/devtools/testing.py) |
| Agent results | `AgentResult`, `AgentPlan`, `SubTask`, `AgentIteration` objects in memory; Git commits when `--auto-commit` is set | `AgenticCoder`, `AgenticAILoop`, the user's repository | None (register V1034 asks for agent work logs) | [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py), [`agent_loop.py`](../../eostudio/core/ai/agent_loop.py) |
| Design system | JSON (`DesignSystem.save_json`), CSS variables, Tailwind configuration, Style Dictionary | design tools, the user | None | [`design_system.py`](../../eostudio/core/ui_flow/design_system.py) |
| UML and specification documents | Dictionaries and Markdown (`ClassDiagram.from_dict`, `TechSpec.to_markdown`, `TaskBreakdown.to_dict`) | design tools, the user | None | [`diagrams.py`](../../eostudio/core/uml/diagrams.py), [`eostudio/core/specs/`](../../eostudio/core/specs/) |
| API collections | JSON (`APICollection.to_dict`) saved by `APIClient.save_collection` | API client, the user | None | [`api_client.py`](../../eostudio/core/devtools/api_client.py) |
| Language-server and debugger messages | JSON-RPC (`LSPMessage`) and Debug Adapter Protocol (`DAPMessage`) over child-process pipes | IDE services, external servers and adapters | Public protocols | [`language_server.py`](../../eostudio/core/ide/language_server.py), [`debugger.py`](../../eostudio/core/ide/debugger.py) |
| EoS framebuffer calls | `ctypes` calls into `libeos_display` (`init`, `draw_pixel`, `draw_rect`, `draw_bitmap`, `flush`) | `EosFrameBuffer`, an eos build | None (unplaced, gap) | [`eos_display.py`](../../eostudio/platform/eos_display.py) |
| Agent skill | `SKILL.md` frontmatter and text; `sch_inventory.py` text or JSON symbol list from `.kicad_sch` | skill authors, external agents | None | [`skills/`](../../skills/) |
| Release video | MP4 plus a metadata manifest (`generate_manifest`) built from Git tags and `CHANGELOG.md` | `ReleaseVideoGenerator`, `release-video.yml` | None | [`release_video.py`](../../eostudio/core/video/release_video.py) |
| CI coverage report | `coverage.xml` uploaded as artifact `coverage-report` | `ci.yml` coverage job, reviewers | — | [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) |

## Flow diagram

Current state.

```mermaid
flowchart LR
  user["User input (GUI, CLI)"] --> editors["Editors and CLI commands"]
  editors <--> project["Project file (.EoStudio JSON)"]
  editors --> gen["Code generators"]
  editors --> exp["Exporters: SVG, DXF, STL, OBJ, glTF"]
  gen --> files["Generated files (user workspace)"]
  exp --> files
  ws["User workspace with native project files"] --> detect["BuildSystemManager.detect()"]
  detect -->|"build.yaml"| ebe["EbuildBackend: argv"]
  detect -->|"other marker or none"| nat["Native tool command"]
  ebe --> ebuild["ebuild process"]
  ebuild -->|"exit status and text"| result["BuildResult"]
  nat -->|"exit status and text"| result
  result --> editors
  editors -.->|"optional"| llm["AI model backend"]
  editors -.->|"hook data"| plugins["Plugins"]
```

Target, per EI25, EI07 and ADR-205 (proposed).

```mermaid
flowchart LR
  draft["EoStudio draft (labelled unapproved)"] --> val["Hardware validation workspace (ePhysicalAI-PCB-Hardware-Designs)"]
  val -->|"V0 to V4 bundle (EC03)"| gate["ebuild HardwareGenerationGate"]
  gate -->|"allowed"| prot["Protected outputs"]
  gate -->|"denied"| none["No output, reason recorded"]
  draft -->|"EC05 plan and result"| plan["ebuild plan"]
  lab["Web Lab (proposed, OD-3)"] -->|"EC13"| draft
```

## Persistence

| Location | Content | Path in code |
| --- | --- | --- |
| User-chosen file | `.EoStudio` project JSON (`EoStudioProject.save` and `load`) | [`project.py`](../../eostudio/formats/project.py) |
| `~/.eostudio/` and `<workspace>/.eostudio/` | Settings by scope (`settings.json` at system, user, workspace and folder scope), `workspace.json`, `recent_projects.json`, extensions, terminal history, cloud helpers | [`config_manager.py`](../../eostudio/core/ide/config_manager.py), [`project_manager.py`](../../eostudio/core/ide/project_manager.py), [`extensions.py`](../../eostudio/core/ide/extensions.py), [`terminal.py`](../../eostudio/core/ide/terminal.py), [`cloud.py`](../../eostudio/core/ide/cloud.py) |
| `~/.EoStudio/plugins/` | Installed plugins and their manifests (a different directory name from `~/.eostudio/` on case-sensitive file systems) | [`plugin_base.py`](../../eostudio/plugins/plugin_base.py) |
| OS keychain | Credentials handled by `SecretsManager`, which uses the OS keychain through the optional `keyring` package when it is installed | [`config_manager.py`](../../eostudio/core/ide/config_manager.py) |
| User workspace | Generated code, exports, build outputs, BOM CSV, Git commits made by the coding agent | [`codegen/`](../../eostudio/codegen/), [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py) |
| Repository | About 98 MB of promotional media under [`promo/`](../../promo/) (651 tracked files) | [`promo/`](../../promo/) |
| In memory only | Collaboration sessions, enterprise users and audit entries, agent results | [`realtime_collab.py`](../../eostudio/core/collaboration/realtime_collab.py), [`auth.py`](../../eostudio/core/enterprise/auth.py), [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py) |

## Flow-matrix rows

The baseline [flow matrix](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/baseline/flow-matrix.csv) lists flows between zones Z0 to Z6. EoStudio runs only in Z5, so it takes part in two rows; the forbidden rows it must deny are also listed in [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny).

| Flow | Source to destination | Class | Required authority or constraint | Negative acceptance | EoStudio's part | Status |
| --- | --- | --- | --- | --- | --- | --- |
| flow F24 | Z5 CI to Z5 independent signer | candidate/evidence | Source digest, tests, role separation | Unapproved candidate rejected; no key export | EoStudio's release candidate would come from its CI through `release.yml` | not implemented: [`release.yml`](../../.github/workflows/release.yml) delegates to `embeddedos-org/ebuild/.github/workflows/_reusable-orchestrator.yml@v1`, which was absent on 2026-12-15 |
| flow F31 | Z5 coding agent or CI identity to Z5 production signing key | forbidden | DENY | Attempt to self-sign or self-approve rejected | `AgenticCoder` and EoStudio's CI are such identities | partial: no signing key or signing step in the repository; no negative test |

Flows F01 to F23 and F25 to F27 (flow-matrix rows) are runtime, update and fleet flows between Z0 to Z4 and Z6; no EoStudio component takes part. The EoS display backend would put EoStudio code on an EoS system, which no row covers (gap in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)).

```mermaid
flowchart LR
  subgraph z5["Zone Z5"]
    agent["AgenticCoder (coding agent)"]
    ci["EoStudio CI: ci.yml, release.yml"]
    signer["Independent signer (not EoStudio)"]
    key["Production signing key (not EoStudio)"]
  end
  ci -->|"flow F24 (target, not implemented)"| signer
  agent -.->|"flow F31 DENY"| key
  ci -.->|"flow F31 DENY"| key
```

## Provenance and evidence records produced

- **Current state.** EoStudio produces no provenance record, test receipt (EC06) or evidence record in the sense of [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) or [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md). `BuildResult` records a boolean `success`, text output and file names, with no digests, tool versions or input identities. The only CI evidence kept is the `coverage-report` artifact ([`ci.yml`](../../.github/workflows/ci.yml)).
- **Target.** Drafts carry an "unapproved" label (ADR-205 decision 1). Evidence for builds comes from ebuild's EC05 result and EoSim or native test receipts (EC06), not from EoStudio. EoStudio displays these records; it never turns a draft into evidence or authorisation. Evidence storage, retention and owner are named under EI18 (EC06).

## Current state

- The `.EoStudio` project file round-trips through `to_dict` and `from_dict`; export supports `obj`, `stl`, `stl_binary`, `svg`, `gltf` and `dxf` and raises `ValueError` for anything else (`EoStudioProject.export` in [`project.py`](../../eostudio/formats/project.py)).
- The CLI `export` command offers `fbx`, `step` and `png` as choices ([`eostudio/cli/main.py`](../../eostudio/cli/main.py)), but no exporter for those formats exists in [`eostudio/formats/`](../../eostudio/formats/), and the command imports a module that does not exist (see [EXECUTION-FLOW.md](EXECUTION-FLOW.md#gaps)).
- Build data crosses to ebuild only as an argv list and returns as exit status and text; no EC05 plan or result object is exchanged.
- No EC13 bridge exists. The web canvas stream is a display protocol for the GUI, not a job, plan or result channel.

## Target state (v10.2.1)

- **EC05 consumer.** EoStudio reads ebuild's versioned plan, task and result (argv, cwd, declared inputs and outputs, tool and environment locks, timeout, authorisation class, native result) instead of scanning text.
- **EC13 producer.** A scoped bridge carrying job, plan and result for an allowed origin, session and project, with manifest digest, operation, target, quota, expiry and cancellation (contract index minimum semantics), for the Web Lab (EB:B10) and local workers (EI07).
- **EC01 and EC03 for PhysicalAI-CAD (EI25).** Drafts reference the product envelope (`build.yaml` and `eos.yaml` plus optional `project.yaml`, [ADR-202](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-202-product-envelope-references-native-project-files.md)) and are submitted to the hardware validation contract.
- **ES03 and ES04 increments.** ES03 "draft and validated circuit" runs EoStudio to hardware to ebuild gate; ES04 "physical geometry" runs hardware and MCAD to EoStudio and ebuild (organisation architecture.md section 9).
- **Redistribution rights.** Remix and export only for designs EI03 marks redistributable (EB:B10, EI25).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| EC05: EoStudio reads ebuild's exit status and text, not a versioned plan or result; no ebuild version requirement is declared | `_summarize` in [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py); module docstring says the CLI was checked against "the ebuild master branch"; contract index EC05 `current_schema_ref` "none" | [EoStudio#153](https://github.com/embeddedos-org/EoStudio/issues/153) (EC05 schema work is EB:B03 in ebuild) |
| EC13: no bridge and no schema; EoStudio is the named producer | Contract index EC13; no bridge module under [`eostudio/`](../../eostudio/); [`web_backend.py`](../../eostudio/platform/web_backend.py) is a display backend | EB:B10 ([EoStudio#148](https://github.com/embeddedos-org/EoStudio/issues/148)), EI07 ([EoStudio#149](https://github.com/embeddedos-org/EoStudio/issues/149)) |
| ES04 names EoStudio as a consumer of PCB geometry (STEP), but EoStudio imports only STL and DXF and no backlog item gives EoStudio this work | [`eostudio/formats/`](../../eostudio/formats/) importers; organisation architecture.md section 9 ES04 row; EB:B09 owners are the hardware repository and ebuild | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| No provenance, receipt or draft label on any EoStudio output | `BuildResult` in [`build_system.py`](../../eostudio/core/devtools/build_system.py); [`codegen/hardware.py`](../../eostudio/codegen/hardware.py) | EI07 ([EoStudio#149](https://github.com/embeddedos-org/EoStudio/issues/149)), EI25 ([EoStudio#152](https://github.com/embeddedos-org/EoStudio/issues/152)) |
| The board configuration consumed by the firmware and device-tree generators is not EC04, and EC04 gives EoStudio no role | `from_board_config` in [`device_tree.py`](../../eostudio/codegen/device_tree.py); contract index EC04 | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| The eOffice HTTP API and the `eosim` Python package API that EoStudio's plugins call have no contract-index row | [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py), [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| Agent work is recorded only as in-memory results and Git commits; register V1034 asks for agent work logs and branch ownership | [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| Committed large media in the repository | [`promo/`](../../promo/) (about 98 MB) | EI18 ([.github#58](https://github.com/embeddedos-org/.github/issues/58)) |
