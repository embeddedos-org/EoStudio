# EoStudio: Architecture document set

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory is the architecture document set for EoStudio, written to the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns EoStudio the **full set** under backlog item EI17 (architecture document set, wave 1). The adoption map does not name a section of the organisation [architecture.md](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md) as a seed for EoStudio; these files draw on architecture.md section 2 (ownership table row for EoStudio), section 3 (engineering plane: ebuild and EoStudio), section 7 (developer and website experience) and section 14 (proposed repository layout), and on the repository's own code.

The older single-file description, [`docs/architecture.md`](../architecture.md), is kept as it is. Where it and this set disagree, this set records the difference (see [Repository-local ADRs and design documents](#repository-local-adrs-and-design-documents)).

## Role in the ecosystem

The adoption map gives EoStudio the role "Editing and workspace experience; Web Lab and PhysicalAI-CAD proposed". In the engineering planes of [ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md), EoStudio belongs to **EP0 Experience** ("CLI, Python SDK (proposed), EoStudio desktop and web, CI integration"; owner "ebuild with EoStudio adapters"). It is an engineering dependency, not a runtime layer (L1 to L10): ADR-201 decision 3 says engineering planes never appear on a deployed device. One display backend in this repository targets an EoS system; that is recorded as a gap in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps).

Today the repository is a Python package (`eostudio/`, version 3.1.0 in [`pyproject.toml`](../../pyproject.toml)) with a Tkinter desktop GUI, a `click` command-line interface, code generators, 2D and 3D format exporters, developer tools, optional AI assistance, a plugin system and agent skills ([`README.md`](../../README.md), [`skills/`](../../skills/)). PhysicalAI-CAD and the Web Lab are **proposed** and exist in no repository (organisation architecture.md and the [glossary](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/glossary.md)).

```mermaid
flowchart LR
  dev["Developer or product team"] --> eostudio["EoStudio (EP0 experience, zone Z5)"]
  eostudio -->|"build.yaml projects, EC05 consumer"| ebuild["ebuild CLI (EP1 to EP4)"]
  eostudio -.->|"optional plugin"| eosim["EoSim (EP5)"]
  eostudio -.->|"optional plugin"| eoffice["eOffice"]
  eostudio -.->|"proposed: drafts only"| hw["ePhysicalAI-PCB-Hardware-Designs (validation workspace)"]
  weblab["Web Lab on www.embeddedos.org (proposed, OD-3)"] -.->|"EC13 (proposed)"| eostudio
```

## Audited maturity

**Experimental** (Phase 1 audit, 2026-12-15, as printed in the adoption map). The only audit ID the adoption map prints for EoStudio is EOSTUDIO-05 (most CLI commands crash; a CLI smoke test over all commands is the adoption action). The repository's own [`README.md`](../../README.md) also labels itself "Experimental" and lists the commands that do not work.

## Document index

| File | Content |
| --- | --- |
| [SYSTEM-OVERVIEW.md](SYSTEM-OVERVIEW.md) | Purpose, scope, context diagram, build and deployment targets |
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | One subsection per subsystem (37), public interfaces, extension points |
| [DATA-FLOW.md](DATA-FLOW.md) | Project file, design data, build requests and results, flow-matrix rows, evidence |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Python dependencies and extras, CI and container pins, external tools, organisation repositories |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | CLI and GUI entry points, build routing, CI and release workflows, end-to-end stages, diagrams 05, 07 and 08 |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Error types, timeouts, pass/fail/not-run semantics, logging |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, zones, forbidden flows, controls present and controls required |

### Subsystem coverage

Subsystems from `git ls-files` at e99e637 (one level deeper inside `eostudio/` and `eostudio/core/`). "Described" means the subsystem has its own subsection with path, responsibility, public interface, internal structure, dependencies and tests. The first pass of this set described 17 of the 37 subsystems; the others were lumped into one row or not mentioned.

| # | Subsystem | Path | Where described | Status |
| --- | --- | --- | --- | --- |
| 1 | CLI | `eostudio/cli/` | [COMPONENT-DESIGN 1](COMPONENT-DESIGN.md#1-cli-eostudiocli), [EXECUTION-FLOW](EXECUTION-FLOW.md#entry-points) | Described, diagram |
| 2 | Desktop application shell | `eostudio/gui/app.py` | [COMPONENT-DESIGN 2](COMPONENT-DESIGN.md#2-desktop-application-shell-eostudioguiapppy), [EXECUTION-FLOW](EXECUTION-FLOW.md#main-sequence-diagrams) | Described |
| 3 | Editors | `eostudio/gui/editors/` | [COMPONENT-DESIGN 3](COMPONENT-DESIGN.md#3-editors-eostudioguieditors) | Described, diagram |
| 4 | Widgets and dialogs | `eostudio/gui/widgets/`, `eostudio/gui/dialogs/` | [COMPONENT-DESIGN 4](COMPONENT-DESIGN.md#4-widgets-and-dialogs-eostudioguiwidgets-eostudioguidialogs) | Described |
| 5 | Display backends | `eostudio/platform/` | [COMPONENT-DESIGN 5](COMPONENT-DESIGN.md#5-display-backends-eostudioplatform), [DATA-FLOW](DATA-FLOW.md#data-objects-and-formats) | Described, diagram; EoS backend unplaced (gap) |
| 6 | Code generators | `eostudio/codegen/` | [COMPONENT-DESIGN 6](COMPONENT-DESIGN.md#6-code-generators-eostudiocodegen) | Described, diagram |
| 7 | Formats | `eostudio/formats/` | [COMPONENT-DESIGN 7](COMPONENT-DESIGN.md#7-formats-eostudioformats), [DATA-FLOW](DATA-FLOW.md#data-objects-and-formats) | Described |
| 8 | Plugins | `eostudio/plugins/` | [COMPONENT-DESIGN 8](COMPONENT-DESIGN.md#8-plugins-eostudioplugins) | Described, diagram |
| 9 | Templates | `eostudio/templates/` | [COMPONENT-DESIGN 9](COMPONENT-DESIGN.md#9-templates-eostudiotemplates) | Described |
| 10 | Promo demo templates | `eostudio/promo/` | [COMPONENT-DESIGN 10](COMPONENT-DESIGN.md#10-promo-demo-templates-eostudiopromo) | Described; no design home |
| 11 | Developer tools | `eostudio/core/devtools/` | [COMPONENT-DESIGN 11](COMPONENT-DESIGN.md#11-developer-tools-eostudiocoredevtools), [EXECUTION-FLOW](EXECUTION-FLOW.md#main-sequence-diagrams), [ERROR-HANDLING](ERROR-HANDLING.md#error-model-and-codes) | Described, diagram |
| 12 | IDE services | `eostudio/core/ide/` | [COMPONENT-DESIGN 12](COMPONENT-DESIGN.md#12-ide-services-eostudiocoreide) | Described, diagram |
| 13 | AI assistance | `eostudio/core/ai/` | [COMPONENT-DESIGN 13](COMPONENT-DESIGN.md#13-ai-assistance-eostudiocoreai), [SECURITY-ARCHITECTURE](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny) | Described, diagram; no design home beyond V1034 (gap) |
| 14 | Collaboration | `eostudio/core/collaboration/` | [COMPONENT-DESIGN 14](COMPONENT-DESIGN.md#14-collaboration-eostudiocorecollaboration) | Described; no design home |
| 15 | Simulation | `eostudio/core/simulation/` | [COMPONENT-DESIGN 15](COMPONENT-DESIGN.md#15-simulation-eostudiocoresimulation) | Described |
| 16 | UI flow and design system | `eostudio/core/ui_flow/` | [COMPONENT-DESIGN 16](COMPONENT-DESIGN.md#16-ui-flow-and-design-system-eostudiocoreui_flow) | Described |
| 17 | Animation | `eostudio/core/animation/` | [COMPONENT-DESIGN 17](COMPONENT-DESIGN.md#17-animation-eostudiocoreanimation) | Described |
| 18 | Prototyping | `eostudio/core/prototyping/` | [COMPONENT-DESIGN 18](COMPONENT-DESIGN.md#18-prototyping-eostudiocoreprototyping) | Described |
| 19 | Geometry | `eostudio/core/geometry/` | [COMPONENT-DESIGN 19](COMPONENT-DESIGN.md#19-geometry-eostudiocoregeometry) | Described |
| 20 | UML | `eostudio/core/uml/` | [COMPONENT-DESIGN 20](COMPONENT-DESIGN.md#20-uml-eostudiocoreuml) | Described |
| 21 | Specifications | `eostudio/core/specs/` | [COMPONENT-DESIGN 21](COMPONENT-DESIGN.md#21-specifications-eostudiocorespecs) | Described; no design home |
| 22 | Scaffolding | `eostudio/core/scaffold/` | [COMPONENT-DESIGN 22](COMPONENT-DESIGN.md#22-scaffolding-eostudiocorescaffold) | Described |
| 23 | Deployment helpers | `eostudio/core/deploy/` | [COMPONENT-DESIGN 23](COMPONENT-DESIGN.md#23-deployment-helpers-eostudiocoredeploy) | Described; no design home |
| 24 | Video | `eostudio/core/video/` | [COMPONENT-DESIGN 24](COMPONENT-DESIGN.md#24-video-eostudiocorevideo) | Described, diagram; no design home |
| 25 | Dashboards | `eostudio/core/ui/` | [COMPONENT-DESIGN 25](COMPONENT-DESIGN.md#25-dashboards-eostudiocoreui) | Described |
| 26 | Enterprise authentication model | `eostudio/core/enterprise/` | [COMPONENT-DESIGN 26](COMPONENT-DESIGN.md#26-enterprise-authentication-model-eostudiocoreenterprise) | Described; unplaced (gap) |
| 27 | Security scanning for user code | `eostudio/core/security/` | [COMPONENT-DESIGN 27](COMPONENT-DESIGN.md#27-security-scanning-for-user-code-eostudiocoresecurity) | Described |
| 28 | Test suite | `tests/` | [COMPONENT-DESIGN 28](COMPONENT-DESIGN.md#28-test-suite-tests), [ERROR-HANDLING](ERROR-HANDLING.md#pass-fail-and-not-run) | Described |
| 29 | Documentation collection | `docs/`, `mkdocs.yml` | [COMPONENT-DESIGN 29](COMPONENT-DESIGN.md#29-documentation-collection-docs), [this file](#repository-local-adrs-and-design-documents) | Described |
| 30 | CI workflows | `.github/workflows/` | [COMPONENT-DESIGN 30](COMPONENT-DESIGN.md#30-ci-workflows-githubworkflows), [EXECUTION-FLOW](EXECUTION-FLOW.md#build-test-and-release-flow) | Described |
| 31 | Agent skills | `skills/` | [COMPONENT-DESIGN 31](COMPONENT-DESIGN.md#31-agent-skills-skills) | Described; no design home (gap) |
| 32 | Agent process documents | `.ai/` and root agent files | [COMPONENT-DESIGN 32](COMPONENT-DESIGN.md#32-agent-process-documents-ai-and-root-files) | Described |
| 33 | Enterprise deployment | `enterprise/` | [COMPONENT-DESIGN 33](COMPONENT-DESIGN.md#33-enterprise-deployment-enterprise), [SYSTEM-OVERVIEW](SYSTEM-OVERVIEW.md#deployment-or-build-targets) | Described; unplaced (gap) |
| 34 | Container build | `Dockerfile`, `docker-compose.yml` | [COMPONENT-DESIGN 34](COMPONENT-DESIGN.md#34-container-build-dockerfile-docker-composeyml), [DEPENDENCY-GRAPH](DEPENDENCY-GRAPH.md#build-and-runtime-dependencies) | Described |
| 35 | Promotional media and scripts | `promo/` | [COMPONENT-DESIGN 35](COMPONENT-DESIGN.md#35-promotional-media-and-scripts-promo), [DATA-FLOW](DATA-FLOW.md#persistence) | Described |
| 36 | Examples | `examples/` | [COMPONENT-DESIGN 36](COMPONENT-DESIGN.md#36-examples-examples) | Described |
| 37 | Packaging and repository metadata | `pyproject.toml` and root metadata | [COMPONENT-DESIGN 37](COMPONENT-DESIGN.md#37-packaging-and-repository-metadata), [DEPENDENCY-GRAPH](DEPENDENCY-GRAPH.md#build-and-runtime-dependencies) | Described |

Vendored third-party code: none is tracked; external components are named in [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md).

## Design-flow traceability

How EoStudio traces to the v10.2.1 design flow material (template rule 8). Status values: implemented, partial, not implemented, not applicable. Register IDs are written plainly (for example V1034, register F05); flow-matrix flows are written "flow Fnn". The capability register's 292 entries were searched for the owner text "EoStudio": only V1034 names it. The other register rows below are entries whose subject EoStudio's code touches.

| Kind | Design item | EoStudio's part | Status | Evidence or reason |
| --- | --- | --- | --- | --- |
| Catalog cluster | Build/SDK/CI (home "ebuild/.github/EoStudio"; acceptance "native parity, protected signing and reproducibility") | EP0 UI over ebuild; component CI | partial | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py), [`ci.yml`](../../.github/workflows/ci.yml); no lock file, no signed release ([DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#gaps)) |
| Catalog cluster | Simulation/HIL (EoSim, ePhysicalAI-PCB-Hardware-Designs) | Client only | not applicable | [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py), [`eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py) (stub) |
| Catalog cluster | Enterprise (eSyncBridge-Agents, eOffice) | Client of eOffice only | not applicable | [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py) |
| Catalog cluster | Agent/MCP (eVera, eFlow) | EoStudio carries coding agents that the cluster does not cover | not applicable (unplaced, gap) | [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py), [`orchestrator.py`](../../eostudio/core/ai/orchestrator.py) |
| Catalog cluster | BSP/HAL (eos) | Generators emit HAL drivers, linker scripts and device trees outside the cluster | not applicable (overlap, gap) | [`codegen/hardware.py`](../../eostudio/codegen/hardware.py), [`codegen/device_tree.py`](../../eostudio/codegen/device_tree.py) |
| Catalog cluster | Media/graphics/audio (eos media) | EoS display backend binds `libeos_display` | not applicable (conflicts with ADR-201 decision 3, gap) | [`eos_display.py`](../../eostudio/platform/eos_display.py) |
| Register | V1034 Engineering agents and release authority (owner "EoStudio/.github/ebuild"; G0, G4; acceptance "Agent work logs and branch ownership, independent CI artifacts, no self-approval or production signing") | Co-owner | partial | No-self-approval rule in [`AGENTS.md`](../../AGENTS.md), [`.ai/reviewer.md`](../../.ai/reviewer.md), [`.ai/release.md`](../../.ai/release.md); no signing step in the repository; agent results are in-memory `AgentResult` objects ([`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py)); no agent work log or branch-ownership record; no backlog item allocates V1034 (gap) |
| Register | HW32 Separation of dev and production authority (owner .github/ebuild/eSec) | Subject to it | partial | Same evidence as V1034; EoStudio holds no signing key |
| Register | register F01 CI orchestration (.github + ebuild) | Consumer | partial | [`ci.yml`](../../.github/workflows/ci.yml), [`linked-issue.yml`](../../.github/workflows/linked-issue.yml); 9 of 13 workflows outside the allowlist ([EXECUTION-FLOW.md](EXECUTION-FLOW.md#build-test-and-release-flow)) |
| Register | register F05 SBOM manager (ebuild + .github) | Subject to it for EoStudio releases | not implemented | No SBOM job in [`.github/workflows/`](../../.github/workflows/); `SecurityScanner.generate_sbom` in [`core/devtools/security.py`](../../eostudio/core/devtools/security.py) serves user projects only |
| Register | register F07 Test orchestration (EoSim + .github + component tests) | Component tests | partial | [`tests/`](../../tests/) through `ci.yml`; two suites exercise no `eostudio` code ([ERROR-HANDLING.md](ERROR-HANDLING.md#gaps)) |
| Register | register F12 Documentation service (component docs) | Component docs | partial | [`docs/`](../); legacy [`docs/architecture.md`](../architecture.md) conflicts with the code |
| Register | V1023 Secure supply-chain evidence (ebuild/.github) | Subject to it | not implemented | No lock file, SBOM or signed release ([DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md#gaps)) |
| Register | V1032 Public claims and repository maturity truth (.github/public portals) | Subject to it | partial | [`README.md`](../../README.md) "Status" lists failing commands; release titles under EI16 |
| Register | L02 Device tree manager (eos devicetree/BSP) | Overlap | not applicable (overlap, gap) | `DeviceTreeGenerator` in [`device_tree.py`](../../eostudio/codegen/device_tree.py) |
| Register | K02 Enterprise SSO (eSec IAM provider) | Overlap | not applicable (overlap, gap) | `AuthManager` in [`auth.py`](../../eostudio/core/enterprise/auth.py) |
| Register | AO05 Agent and worker isolation (eSec/platform) | EoStudio's agents are not named | not applicable (unplaced, gap) | [`eostudio/core/ai/`](../../eostudio/core/ai/) |
| Register | V1011 Display/graphics and input (media/experience) | Overlap through the EoS backend | not applicable (gap) | [`eos_backend.py`](../../eostudio/platform/eos_backend.py) |
| Flow | flow F24 Z5 CI to Z5 independent signer (candidate and evidence) | Source of EoStudio release candidates | not implemented | [`release.yml`](../../.github/workflows/release.yml) delegates to an ebuild reusable workflow absent at `@v1`; [DATA-FLOW.md](DATA-FLOW.md#flow-matrix-rows) |
| Flow | flow F31 Z5 coding agent or CI identity to production signing key: DENY | Must deny (EoStudio has a coding agent and CI) | partial | No signing key or signing step in the repository; no negative test ([SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md#forbidden-flows-to-deny)) |
| Flow | flow F13 Z3 agent/MCP adapter to Z2 workflowd | None: EoStudio's agents work in the Z5 workspace | not applicable | [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py) |
| Flow | flows F28, F29, F30, F32, F33, F34 (forbidden) | No EoStudio component in Z0 to Z4 or Z6 | not applicable | The EoS display backend is the exception to watch (gap) |
| Flow | flows F01 to F23, F25 to F27 | Runtime and release flows | not applicable | EoStudio is engineering plane only |
| Diagram | `diagrams/00-end-to-end-flow.mmd` nodes S1, S2, S3, S4 | Entry, EP0, draft editing, calls ebuild | partial | [EXECUTION-FLOW.md](EXECUTION-FLOW.md#place-in-the-end-to-end-flow) |
| Diagram | `diagrams/01-ecosystem.mmd` node ST "Engineering entry: EoStudio, CLI, Web Lab proposed" | Desktop entry | partial | Desktop and CLI exist; Web Lab does not |
| Diagram | `diagrams/02-ownership-and-dependencies.mmd` node IDE "EoStudio" with edge to BUILD | Depends on ebuild | partial | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py); the dispatcher also drives 16 other build systems (EI21) |
| Diagram | `diagrams/03-adoption-journeys.mmd` nodes REMIX, DRAFT, PROBE | PhysicalAI-CAD remix and draft; Journey A probe through ebuild | not implemented | No PhysicalAI-CAD module; `BuildSystemManager.detect()` is read-only marker detection |
| Diagram | `diagrams/04-hardware-authorization.mmd` nodes DRAFT, PREVIEW | Untrusted draft and local preview | partial | [`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py) drafts with no label and no hand-off |
| Diagram | `diagrams/05-build-dag.mmd` | No node; requests enter at RES through ebuild | not applicable | [EXECUTION-FLOW.md](EXECUTION-FLOW.md#place-in-diagrams-05-07-and-08) |
| Diagram | `diagrams/06-runtime.mmd` | No node | not applicable | EoS display backend conflicts (gap) |
| Diagram | `diagrams/07-update-feedback.mmd` nodes ISSUE, PLAN, TEST, APPROVE | EoStudio's own change loop | partial | [`linked-issue.yml`](../../.github/workflows/linked-issue.yml), [`ci.yml`](../../.github/workflows/ci.yml) |
| Diagram | `diagrams/08-qualification-lanes.mmd` nodes B4 (EB:B10), P11 (EI11a), G6 | Web Lab, pilots | not implemented | EB:B10, EI11a, EI11b open |
| Diagram | `diagrams/09-storage-and-silicon.mmd` node HSI and BSP | No node; the generators take no HSI (EC04) input | not applicable (overlap, gap) | `FirmwareGenerator` |
| Diagram | `baseline/diagrams/07-engineering.mmd` nodes S (source) and V (review and CI tests) | Source and CI | partial | [`ci.yml`](../../.github/workflows/ci.yml) |
| Diagram | `baseline/diagrams/01` to `06` and `08` | Runtime, hardware, storage, update, control and gates | not applicable | Engineering plane only |
| Stage | Stage 1 intent and discovery | Desktop workspace and editor; Web Lab entry | partial | CLI largely broken (EOSTUDIO-05); no Web Lab |
| Stage | Stage 2 engineering plan | EP0; EC05 consumer | partial | Argv only, no plan consumed |
| Stage | Stage 3 hardware design and validation | Draft editing and preview only | partial | Hardware editor; no hand-off (EI25, EI07) |
| Stage | Stage 4 native build | Calls ebuild for embedded targets | partial | `build.yaml` routed to ebuild; Make fallback otherwise (EI21) |
| Stage | Stage 5 verification | Display EC06 receipts (target) | not implemented | `BuildResult` is boolean |
| Stage | Stage 7 release (independent tool scope, ADR-204 decision 4) | Own tool release | not implemented | No release of 3.1.0; EI27 |
| Stage | Stage 12 feedback and change | Issues and linked-issue policy | partial | [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) |
| Stage | Stages 6, 8, 9, 10, 11 | None | not applicable | Runtime plane and composition |
| Contract | EC05 build plan / task/result | Consumer | partial | Argv and text only ([EoStudio#153](https://github.com/embeddedos-org/EoStudio/issues/153)) |
| Contract | EC13 web/local/worker bridge | Producer | not implemented | No bridge module; [`web_backend.py`](../../eostudio/platform/web_backend.py) is a display stream |
| Contract | EC01 product intent envelope | Not listed; `build.yaml` used as a detection marker | partial | `_DETECTION_ORDER` in [`build_system.py`](../../eostudio/core/devtools/build_system.py); `eos.yaml` and `project.yaml` not read |
| Contract | EC02 target capability record | Not listed; EoSim platform names are built in | not implemented | [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) |
| Contract | EC03 hardware validation and authorization | Target submitter of drafts (EI25, EI07) | not implemented | No hand-off code |
| Contract | EC04 hardware/software interface | Not listed; generators produce HSI-derived artefacts from a free-form dictionary | not applicable (overlap, gap) | [`codegen/hardware.py`](../../eostudio/codegen/hardware.py) |
| Contract | EC06 test receipt | Target reader | not implemented | `BuildResult`, `TestSuite` |
| Contract | EC07 component release | Producer (each producer repository) | not implemented | No component manifest; EI27 |
| Contract | none | EoStudio to eOffice HTTP API; EoStudio to the `eosim` Python package | not applicable (no contract row, gap) | [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py), [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) |

## Organisation ADRs

The adoption map lists EoStudio as a **reference** (ref) repository for four ADRs and as a ratifier of none. All organisation ADRs are Proposed.

| ADR | Relation | Status in this repository at e99e637 |
| --- | --- | --- |
| [ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) Engineering planes EP0 to EP6 separate from runtime layers | ref | Not started: no `decisions/` directory exists. The EoS display backend conflicts with decision 3 (gap) |
| [ADR-202](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-202-product-envelope-references-native-project-files.md) Product envelope references native project files | ref | Not started |
| [ADR-204](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-204-two-entry-journeys-and-three-release-scopes.md) Two entry journeys and three release scopes | ref | Not started |
| [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) Separate draft, evidence, generation, signing and field authority | ref | Not started |

[ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) (trust zones) and [ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) (typed evidence) are cited in the target-state sections because the template requires it; EoStudio neither ratifies nor references them in the adoption map. Adoption issue [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) lists the reference records to add (`decisions/RATIFY-ADR-201.md`, `-202`, `-204`, `-205`).

## Contracts produced and consumed

From the [contract index](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/contracts/contract-index.csv):

| Contract | EoStudio role | Authority | Schema today | Current state in this repository |
| --- | --- | --- | --- | --- |
| EC05 Build plan / task/result | Consumer (with ebuild executors and CI lanes) | ebuild | none | `eostudio/core/devtools/ebuild_backend.py` calls the `ebuild` CLI and reads its exit status and text output; no versioned plan or result format is consumed |
| EC13 Web/local/worker bridge | Producer (consumers: ebuild; Web Lab, proposed) | EoStudio + ebuild | none ("EoStudio ebuild_backend.py is the current CLI consumer") | No bridge exists. `eostudio/platform/web_backend.py` is a display backend that streams draw commands to a browser canvas; it is not an EC13 implementation |

EC01, EC02, EC03, EC04, EC06 and EC07 do not list EoStudio but touch its code or its target; see the traceability table above and [DATA-FLOW.md](DATA-FLOW.md).

## Backlog items owned

| Item | Title | GitHub issue | EoStudio role |
| --- | --- | --- | --- |
| EB:B10 | EoStudio PhysicalAI-CAD web launch | [EoStudio#148](https://github.com/embeddedos-org/EoStudio/issues/148) | Co-owner with `www.embeddedos.org` |
| EI07 | PhysicalAI-CAD draft/validation/generation boundary | [EoStudio#149](https://github.com/embeddedos-org/EoStudio/issues/149) | Co-owner with ePhysicalAI-PCB-Hardware-Designs and ebuild |
| EI11a | Standalone developer pilot | [ebuild#570](https://github.com/embeddedos-org/ebuild/issues/570) | Co-owner with ebuild |
| EI11b | Reference-product pilot publishing | [EoStudio#150](https://github.com/embeddedos-org/EoStudio/issues/150) | Co-owner with the portals and eBooks |
| EI17 | Architecture doc set wave 1 | [ebuild#571](https://github.com/embeddedos-org/ebuild/issues/571) | Co-owner (this document set) |
| EI18 | Evidence store and CI hygiene | [.github#58](https://github.com/embeddedos-org/.github/issues/58) | Co-owner (about 98 MB of committed media) |
| EI21 | Component boundary migrations | [eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140) | Co-owner (build dispatcher through ebuild adapters) |
| EI25 | EoStudio desktop PhysicalAI-CAD workspace | [EoStudio#152](https://github.com/embeddedos-org/EoStudio/issues/152) | Co-owner with ePhysicalAI-PCB-Hardware-Designs |
| EI27 | Component release-lane conformance | [.github#60](https://github.com/embeddedos-org/.github/issues/60) | Co-owner (one tag-triggered release path) |
| EI28 | Typed results and not-run reporting in component repositories | [.github#61](https://github.com/embeddedos-org/.github/issues/61) | Co-owner (typed results; placeholder suites reported as not run) |
| EI35 | Licence and version metadata consistency | [eOffice#142](https://github.com/embeddedos-org/eOffice/issues/142) | Co-owner (one version source) |

EI29 ([embeddedos-stack#71](https://github.com/embeddedos-org/embeddedos-stack/issues/71)) names "the eFlow flow document shared with EoStudio, ebuild and EoSim"; EoStudio is not an owner, and no such document exists in this repository at e99e637 (`rg -i eflow eostudio` finds nothing).

## Repository-local ADRs and design documents

No repository-local ADR exists: there is no `decisions/` and no `docs/adr/` directory at e99e637. Per the adoption map notes, EoStudio records ratifications and local decisions in `decisions/`.

Design documents in the repository and how they relate to this set:

| Document | What it says | Relation |
| --- | --- | --- |
| [`docs/architecture.md`](../architecture.md) | Two concatenated "EoStudio Architecture" sections: GUI layer, core engines (geometry, rendering, physics, image, game), LLM integration, file pipeline, platform table including "EoS: EoS Display HAL", branch strategy | **Superseded** by this set; **conflicts** where it names `rendering`, `physics`, `image` and `game` engines that do not exist ([EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154)) and where it lists EoS as a GUI platform, against ADR-201 decision 3 (gap in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| [`AGENTS.md`](../../AGENTS.md) | Package layout, build through ebuild, no self-approval, validation commands | **Agrees** |
| [`docs/agent-skills-catalog.md`](../agent-skills-catalog.md) | Org-wide skills format contract and an "Agent fabric" | **Conflict** with the design package: the v10.2.1 design has no skills or Agent fabric entry, so an org-wide contract lives outside the org design (gap) |
| [`docs/kicon-asia-2026-talk-proposal.md`](../kicon-asia-2026-talk-proposal.md) | Draft talk ("NOT submitted") on "EoStudio's MCP surface for schematic capture" | **Conflict** with the code: no MCP module exists (`rg -i mcp eostudio` finds nothing); the design places Agent/MCP in eVera and eFlow (gap) |
| [`docs/plugin-guide.md`](../plugin-guide.md) | Plugin manifest, hooks, `install_from_path`, `install_from_git`, directories `~/.EoStudio/plugins/` and `./plugins/` | **Agrees**, except that `PluginManager` searches only `~/.EoStudio/plugins` by default ([`plugin_base.py`](../../eostudio/plugins/plugin_base.py)) |
| [`docs/integration-guide.md`](../integration-guide.md) | EoSim integration through the plugin, "22 boards", build-system integration | **Partial conflict**: the 22 boards are the plugin's built-in fallback list, not EoSim data ([EoStudio#44](https://github.com/embeddedos-org/EoStudio/issues/44)) |
| [`docs/api-reference.md`](../api-reference.md), [`docs/editors-guide.md`](../editors-guide.md), [`docs/codegen-guide.md`](../codegen-guide.md), [`docs/ai-guide.md`](../ai-guide.md) | User guides per subsystem | **Agree** at the class-name level; six editors in the editors guide are placeholder frames in the code |
| [`docs/getting-started.md`](../getting-started.md) | Install and first steps; shows `EoStudio, version 0.1.0` | **Conflict** on the version (package 3.1.0); covered by EI35 |
| [`examples/README.md`](../../examples/README.md) | "5 complete example projects" | **Conflict**: the directory holds only the README; projects come from templates |
| [`enterprise/docs/deployment-guide.md`](../../enterprise/docs/deployment-guide.md) | Docker and Kubernetes deployment | **Not reconciled with the design**: no placement for hosted EoStudio (gap) |
| [`docs/wiki/`](../wiki/) | Wiki snapshot (development, security, FAQ) | **Agrees** in content; it is a dated snapshot that records inspected commit `2711efe` and "32 test-related paths among 947 files" ([`docs/wiki/Development.md`](../wiki/Development.md)), not e99e637 |
| [`docs/book/book.md`](../book/book.md) | Book "The Definitive Technical Reference"; chapter 3 "System Architecture" lists core packages `rendering`, `physics`, `cad`, `game`, `image`, `hardware` and `interior`, NURBS and CSG geometry, a "10 commands" CLI, "12 visual editors" and "5 project templates"; built to PDF by `book-build.yml` and attached to releases (job `attach-to-release`) | **Conflict**: none of those `eostudio/core/` packages exists, `eostudio/core/geometry/` has no CSG or NURBS code, the CLI has 42 top-level names, `EditorManager` has 13 keys and `BUILTIN_TEMPLATES` has six entries (gap below) |
| [`llms.txt`](../../llms.txt), [`llms-full.txt`](../../llms-full.txt) | LLM index; `llms.txt` links the legacy `docs/architecture.md` as "EoStudio Architecture", and `llms-full.txt` concatenates the docs, including the legacy architecture text (`rendering/`, `physics/`) | **Conflict** (derived from the legacy architecture description; gap below) |
| [`docs/site/index.html`](../site/index.html) | Product page: "12 editors", "30+ code generators" | **Conflict** on the editor count: `EditorManager` has 13 keys, six of them placeholder frames (gap below) |
| [`docs/release-video-guide.md`](../release-video-guide.md) | Release-video generation guide | **Agrees** at the class-name level (`ReleaseVideoGenerator`, `ChangelogParser`) |
| Root agent process documents ([`ORCHESTRATION.md`](../../ORCHESTRATION.md), [`VERIFY.md`](../../VERIFY.md), [`QUALITY.md`](../../QUALITY.md), [`TESTING.md`](../../TESTING.md), [`MODES.md`](../../MODES.md), [`HANDOFF.md`](../../HANDOFF.md), [`MEMORY.md`](../../MEMORY.md), [`TASKS.md`](../../TASKS.md), [`CLAUDE.md`](../../CLAUDE.md)) | Working rules and ledgers for engineering agents | **Agree** (process rules; described in [COMPONENT-DESIGN 32](COMPONENT-DESIGN.md#32-agent-process-documents-ai-and-root-files)) |

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Adoption issue: [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151)
- Backlog issues: [EoStudio#148](https://github.com/embeddedos-org/EoStudio/issues/148) (EB:B10), [EoStudio#149](https://github.com/embeddedos-org/EoStudio/issues/149) (EI07), [ebuild#570](https://github.com/embeddedos-org/ebuild/issues/570) (EI11a), [EoStudio#150](https://github.com/embeddedos-org/EoStudio/issues/150) (EI11b), [ebuild#571](https://github.com/embeddedos-org/ebuild/issues/571) (EI17), [.github#58](https://github.com/embeddedos-org/.github/issues/58) (EI18), [eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140) (EI21), [EoStudio#152](https://github.com/embeddedos-org/EoStudio/issues/152) (EI25), [.github#60](https://github.com/embeddedos-org/.github/issues/60) (EI27), [.github#61](https://github.com/embeddedos-org/.github/issues/61) (EI28), [eOffice#142](https://github.com/embeddedos-org/eOffice/issues/142) (EI35)

## How to keep the set current

1. When a pull request changes a path cited here, update the affected file in the same pull request; a new top-level directory gets a COMPONENT-DESIGN subsection and a row in the coverage table.
2. Re-verify every cited path and the "Last verified against" commit before changing Status from Proposed to Accepted.
3. Close a row in a Gaps table only when the tracking issue is closed with evidence (a test, a CI job or a document in this repository).
4. Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation `.markdownlint.json`.
5. Never add security findings to this set; they go through private advisories (EI15).

## Gap tracking

The gaps in the first pass that no existing backlog item covered are tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (one checklist; the P1 gap has its own issue, [EoStudio#153](https://github.com/embeddedos-org/EoStudio/issues/153)). Organisation-level gaps found in the same pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml). Gaps found in the second pass (2026-12-16, design-flow traceability) are in the "Second pass" section of [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154); those whose fix belongs in the organisation design are tracked there by EI36 to EI40 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml) or by open decisions OD-13 to OD-16 ([open decisions](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/open-decisions.md)).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No reference records for ADR-201, ADR-202, ADR-204 and ADR-205 | No `decisions/` directory at e99e637 | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) |
| The legacy single-file architecture description disagrees with the code | [`docs/architecture.md`](../architecture.md) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| Register V1034 (engineering agents and release authority) names EoStudio as co-owner, but no backlog item allocates it and the repository has no agent work log or branch-ownership mechanism | Capability register V1034; no V1034 reference in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml); [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py) keeps results in memory | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| In-repository documents describe things the code does not have: an MCP surface (talk draft), five example projects, a project-local plugin directory, and (book, LLM index, product page) core engines, NURBS and CSG geometry and editor, command and template counts that the code does not match | [`docs/kicon-asia-2026-talk-proposal.md`](../kicon-asia-2026-talk-proposal.md), [`examples/README.md`](../../examples/README.md), [`docs/plugin-guide.md`](../plugin-guide.md), [`docs/book/book.md`](../book/book.md) chapter 3, [`llms-full.txt`](../../llms-full.txt), [`docs/site/index.html`](../site/index.html); [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) covers only `docs/architecture.md` | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| The contract index has no row for EoStudio's two plugin interfaces (eOffice HTTP API, `eosim` Python package), and EI29's list does not name them | [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py), [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py); contract index; EI29 acceptance criteria | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
| Design-placement gaps for the EoS display backend, AI agents, agent skills, enterprise surfaces and the EC04 overlap | [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see COMPONENT-DESIGN) |
