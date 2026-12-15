# EoStudio: Architecture document set

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This directory is the architecture document set for EoStudio, written to the organisation [architecture template](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture-template.md). The [adoption map](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/adoption-map.md) assigns EoStudio the **full set** under backlog item EI17 (architecture document set, wave 1). The adoption map does not name a section of the organisation [architecture.md](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/architecture.md) as a seed for EoStudio; these files draw on architecture.md section 2 (ownership table row for EoStudio) and section 3 (engineering plane: ebuild and EoStudio), and on the repository's own code.

The older single-file description, [`docs/architecture.md`](../architecture.md), is kept as it is. Where it and this set disagree, this set records the difference as a gap (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)).

## Role in the ecosystem

The adoption map gives EoStudio the role "Editing and workspace experience; Web Lab and PhysicalAI-CAD proposed". In the engineering planes of [ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md), EoStudio belongs to **EP0 Experience** ("CLI, Python SDK (proposed), EoStudio desktop and web, CI integration"; owner "ebuild with EoStudio adapters"). It is an engineering dependency, not a runtime layer (L1 to L10): nothing in EoStudio runs on a deployed device.

Today the repository is a Python package (`eostudio/`, version 3.1.0 in [`pyproject.toml`](../../pyproject.toml)) with a Tkinter desktop GUI, a `click` command-line interface, code generators, 2D and 3D format exporters, developer tools, optional AI assistance and a plugin system ([`README.md`](../../README.md)). PhysicalAI-CAD and the Web Lab are **proposed** and exist in no repository (organisation architecture.md and the [glossary](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/glossary.md)).

```mermaid
flowchart LR
  dev["Developer or product team"] --> eostudio["EoStudio (EP0 experience)"]
  eostudio -->|"build.yaml projects"| ebuild["ebuild CLI (EP1 to EP4)"]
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
| [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md) | Packages under `eostudio/`, public interfaces, extension points |
| [DATA-FLOW.md](DATA-FLOW.md) | Project file, design data, build requests and results, evidence |
| [DEPENDENCY-GRAPH.md](DEPENDENCY-GRAPH.md) | Python dependencies and extras, external tools, organisation repositories |
| [EXECUTION-FLOW.md](EXECUTION-FLOW.md) | CLI and GUI entry points, build routing, CI and release workflows, end-to-end stages |
| [ERROR-HANDLING.md](ERROR-HANDLING.md) | Error model, timeouts, pass/fail/not-run semantics, logging |
| [SECURITY-ARCHITECTURE.md](SECURITY-ARCHITECTURE.md) | Assets, trust boundaries, controls present and controls required |

## Organisation ADRs

The adoption map lists EoStudio as a **reference** (ref) repository for four ADRs and as a ratifier of none. All organisation ADRs are Proposed.

| ADR | Relation | Status in this repository at e99e637 |
| --- | --- | --- |
| [ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) Engineering planes EP0 to EP6 separate from runtime layers | ref | Not started: no `decisions/` directory exists |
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

Details are in [DATA-FLOW.md](DATA-FLOW.md).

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

## Repository-local ADRs

None. The repository has no `decisions/` and no `docs/adr/` directory at e99e637. Per the adoption map notes, EoStudio records ratifications and local decisions in `decisions/`.

## Organisation design

- Package: <https://github.com/embeddedos-org/.github/tree/master/docs/ecosystem>
- End-to-end flow: <https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/end-to-end-flow.md>
- Adoption issue: [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151)
- Backlog issues: [EoStudio#148](https://github.com/embeddedos-org/EoStudio/issues/148) (EB:B10), [EoStudio#149](https://github.com/embeddedos-org/EoStudio/issues/149) (EI07), [ebuild#570](https://github.com/embeddedos-org/ebuild/issues/570) (EI11a), [EoStudio#150](https://github.com/embeddedos-org/EoStudio/issues/150) (EI11b), [ebuild#571](https://github.com/embeddedos-org/ebuild/issues/571) (EI17), [.github#58](https://github.com/embeddedos-org/.github/issues/58) (EI18), [eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140) (EI21), [EoStudio#152](https://github.com/embeddedos-org/EoStudio/issues/152) (EI25)

## How to keep the set current

1. When a pull request changes a path cited here, update the affected file in the same pull request.
2. Re-verify every cited path and the "Last verified against" commit before changing Status from Proposed to Accepted.
3. Close a row in a Gaps table only when the tracking issue is closed with evidence (a test, a CI job or a document in this repository).
4. Lint with `npx -y markdownlint-cli2 "docs/architecture/*.md"` using the organisation `.markdownlint.json`.
5. Never add security findings to this set; they go through private advisories (EI15).

## Gap tracking

The gaps in this set that no existing backlog item covered are tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (one checklist; P1 gaps have their own linked issues). Organisation-level gaps found in the same pass became backlog items EI27 to EI35 in the [ecosystem backlog](https://github.com/embeddedos-org/.github/blob/master/docs/ecosystem/backlog/ecosystem-backlog.yaml).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No reference records for ADR-201, ADR-202, ADR-204 and ADR-205 | No `decisions/` directory at e99e637 | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) |
| The legacy single-file architecture description disagrees with the code (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) | [`docs/architecture.md`](../architecture.md) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
