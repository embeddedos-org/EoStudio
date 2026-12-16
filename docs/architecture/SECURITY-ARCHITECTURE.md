# EoStudio: Security architecture

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

This file describes assets, trust boundaries, controls that exist and controls the organisation design requires. Open security findings are tracked through private security advisories (backlog item EI15); this document does not describe them. Vulnerability reports follow [`SECURITY.md`](../../SECURITY.md).

## Assets

| Asset | Where it lives |
| --- | --- |
| User source code and native project files opened in the workspace | User workspace (outside the repository) |
| Project files and design data, including draft hardware designs that may carry third-party rights | `.EoStudio` JSON files ([`eostudio/formats/project.py`](../../eostudio/formats/project.py)); hardware editor state ([`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py)) |
| Credentials for AI providers and other services | Environment variables read by [`llm_client.py`](../../eostudio/core/ai/llm_client.py) and [`multi_model_router.py`](../../eostudio/core/ai/multi_model_router.py); `SecretsManager` in [`config_manager.py`](../../eostudio/core/ide/config_manager.py) |
| Installed plugins | `~/.EoStudio/plugins/` ([`plugin_base.py`](../../eostudio/plugins/plugin_base.py)) |
| Build outputs produced by ebuild and native tools | User workspace |
| Repository integrity and CI identity | GitHub repository, [`.github/workflows/`](../../.github/workflows/), [`CODEOWNERS`](../../CODEOWNERS) |
| The user's Git history, which the coding agent can commit to when asked | User repository ([`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py) `_commit`) |
| Agent skills and agent rules read by external coding agents | [`skills/`](../../skills/), [`AGENTS.md`](../../AGENTS.md), [`.ai/`](../../.ai/) |
| Release workflow authority | [`release.yml`](../../.github/workflows/release.yml), which delegates to the ebuild reusable orchestrator |

## Trust boundaries and zones

[ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) defines zones Z0 to Z6. EoStudio and its CI run in **Z5** (engineering, CI, simulation and offline signing). The end-to-end flow's authority table assigns "Draft editing and preview" to "Developer in EoStudio, Web Lab or CLI" in Z5 (untrusted workspace): it may edit drafts, run previews and propose changes and pull requests; it must never call protected generators, sign, program devices or hold release keys. No EoStudio component is placed in device zones Z0 to Z4 or in Z6 by the design. Diagram `diagrams/04-hardware-authorization.mmd` places EoStudio's output at the DRAFT node ("Untrusted draft or existing source") and the PREVIEW node ("Separate local preview: not a hardware authorization"); diagram `diagrams/06-runtime.mmd` (gateway Z1 to Z4, device Z0, fleet Z6) has no EoStudio node.

| Zone (ADR-207) | EoStudio parts in it | Basis |
| --- | --- | --- |
| Z5 engineering workstation (untrusted workspace) | CLI, desktop GUI, editors, generators, developer tools, IDE services, AI assistance and coding agent, plugins, local listeners | End-to-end flow authority row "Draft editing and preview" |
| Z5 CI | `ci.yml`, `codeql.yml`, `scorecard.yml`, `release.yml` and the other workflows | End-to-end flow authority row "Pull-request CI identity" |
| No zone assigned | EoS display backend (runs on an EoS system); hosted enterprise deployment (`enterprise/`) | Not placed by the design; recorded as gaps below |
| Z0 to Z4, Z6 | None | ADR-201 decision 3 |

```mermaid
flowchart LR
  subgraph z5ws["Z5: developer workstation (untrusted workspace)"]
    user["User"]
    eostudio["EoStudio process"]
    plugins["Plugins (~/.EoStudio/plugins)"]
    tools["ebuild and native tool processes"]
    files["Workspace files and project files"]
  end
  subgraph ext["External services (optional)"]
    llm["AI model providers"]
    eoffice["eOffice backend (localhost)"]
  end
  subgraph z5ci["Z5: GitHub Actions"]
    ci["ci.yml, codeql.yml, scorecard.yml"]
    rel["release.yml → ebuild orchestrator"]
  end
  hw["Hardware validation and HardwareGenerationGate (not EoStudio)"]
  user --> eostudio
  eostudio <-->|"B1 file read and write"| files
  eostudio -->|"B2 argv"| tools
  eostudio <-->|"B3 hooks"| plugins
  eostudio <-->|"B4 network"| llm
  eostudio <-->|"B4 network"| eoffice
  files -->|"B5 pull request"| ci
  ci -->|"B6 tag"| rel
  eostudio -.->|"B7 drafts only (target)"| hw
```

| Boundary | Crossing | Notes |
| --- | --- | --- |
| B1 | EoStudio reads and writes workspace and project files | Files opened in the workspace are user-controlled input |
| B2 | EoStudio starts ebuild and native build tools as child processes | Child processes run with the user's rights |
| B3 | EoStudio loads and calls plugins | Plugins are third-party code that EoStudio loads |
| B4 | EoStudio talks to AI providers, the eOffice backend, and (when started) its own WebSocket and HTTP listeners | All optional; default addresses are listed in [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#public-interfaces) |
| B5 | Contributions enter CI | Pull requests from contributors |
| B6 | Tags trigger release workflows | Release authority sits in the ebuild orchestrator and the organisation release rules |
| B7 | Drafts leave EoStudio for hardware validation | Target only (EI07, EI25); EoStudio holds no hardware authority |

## Forbidden flows to deny

The baseline flow matrix marks flows F28 to F34 as forbidden. These are required controls, written generically; the status says whether the repository holds the mechanism.

| Flow | Forbidden path | Required control for EoStudio | Status |
| --- | --- | --- | --- |
| flow F31 | Z5 coding agent or CI identity to the production signing key | EoStudio's coding agent (`AgenticCoder`) and its CI never hold, request or use a production signing key, and never approve their own release; a negative test shows an attempt is rejected (end-to-end flow authority table; register V1034, HW32; ADR-205) | partial: no signing key or signing step exists in the repository, and [`AGENTS.md`](../../AGENTS.md) forbids self-approval; no negative test |
| flow F28 | Z3 any to Z0 output or driver | Not applicable while EoStudio stays in Z5; an engineering tool has no direct path to a HAL or actuator (ADR-207 decision 2) | not applicable; the EoS display backend must not become such a path (gap) |
| flow F29 | Z3 any to Z1 key export or audit deletion | Not applicable (no Z1 or Z3 component) | not applicable |
| flow F30 | Z2 ordinary or Z3 any to Z4 activation or slot write | Not applicable; EoStudio does not program devices (`EbuildBackend` has no flash verb) | not applicable |
| flow F32 | Z6 cloud or fleet to Z0 actuator | Not applicable; the hosted enterprise deployment must not gain device access (gap) | not applicable |
| flow F33 | Z3 model worker to arbitrary network or device node | Not applicable to Z5 tools; EoStudio's model calls are workstation calls | not applicable |
| flow F34 | MQTT any topic to Z0 raw actuation | Not applicable (no MQTT client in `eostudio/`; one template description in `samples.py` mentions MQTT) | not applicable |

```mermaid
flowchart LR
  subgraph z5["Zone Z5"]
    agent["AgenticCoder"]
    ci["EoStudio CI identity"]
    gui["EoStudio GUI and tools"]
  end
  key["Production signing key"]
  hal["Z0 HAL, drivers, actuators"]
  slot["Z4 activation and slot write"]
  agent -.->|"flow F31 DENY"| key
  ci -.->|"flow F31 DENY"| key
  gui -.->|"no path (ADR-207 decision 2)"| hal
  gui -.->|"no path: no flash verb"| slot
```

## Identities, keys and signing

- EoStudio holds no signing key and performs no signing. Under [ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md), drafting and preview need no authorisation and their output is always labelled unapproved; protected generation belongs to ebuild `HardwareGenerationGate`; release signing belongs to a release signer under the `.github` release rules, never to the build tool.
- The release workflow grants `contents`, `packages`, `id-token` and `attestations` write permissions to the job that calls `embeddedos-org/ebuild/.github/workflows/_reusable-orchestrator.yml@v1` ([`release.yml`](../../.github/workflows/release.yml)). Signing and attestation, if any, would happen in that reusable workflow, outside this repository; `embeddedos-org/ebuild` has no `v1` ref and no `.github/workflows/_reusable-orchestrator.yml` on its default branch (GitHub API returned 404 for both on 2026-12-15), so no signing or attestation step for EoStudio is verified.
- User credentials for AI providers are supplied by the user through environment variables or stored through `SecretsManager`, which uses the OS keychain through the optional `keyring` package ([`config_manager.py`](../../eostudio/core/ide/config_manager.py)).

## Supply-chain controls

Present at e99e637:

| Control | Path |
| --- | --- |
| Default workflow token limited to `contents: read` in the main CI workflow | [`ci.yml`](../../.github/workflows/ci.yml) |
| Dependency audit of declared dependencies with `pip-audit --strict` and static analysis with `bandit` | `security` job in [`ci.yml`](../../.github/workflows/ci.yml) |
| CodeQL code scanning | [`codeql.yml`](../../.github/workflows/codeql.yml) |
| OSSF Scorecard with SARIF upload | [`scorecard.yml`](../../.github/workflows/scorecard.yml) |
| Organisation linked-issue policy, called by full commit SHA | [`linked-issue.yml`](../../.github/workflows/linked-issue.yml) |
| Code-owner review for every path | [`CODEOWNERS`](../../CODEOWNERS) |
| Private vulnerability reporting policy and engineering security standard | [`SECURITY.md`](../../SECURITY.md), [`SECURITY-STANDARDS.md`](../../SECURITY-STANDARDS.md) |

Required by the design: workflows only from the organisation allowlist, with `ci.yml` calling the reusable workflow guard and pull-request CI/CD waiting for an approving review (EI18); dependencies and workflow references resolved to immutable identities, with SBOM and provenance on release candidates prepared through EP6 ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md), [ADR-202](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-202-product-envelope-references-native-project-files.md) decision 4).

## Controls present today

| Control | What it does | Path | Test |
| --- | --- | --- | --- |
| ebuild argv translation | Runs `ebuild` only as an argv list, accepts only real ebuild verbs and a per-verb flag allowlist, and raises `EbuildBackendError` before running anything it cannot translate | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) | [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) (`TestEbuildBackendFailsClosed`) |
| Read-only build detection | `BuildSystemManager.detect()` checks marker files and reads `pyproject.toml` text; it does not run project code | [`build_system.py`](../../eostudio/core/devtools/build_system.py) | [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) (`TestEbuildProjectDetection`) |
| Credential storage through the OS keychain | `SecretsManager` uses `keyring` when installed | [`config_manager.py`](../../eostudio/core/ide/config_manager.py) | not verified |
| Plugin hook time limit | `fire_hook` stops waiting for a hook after `PLUGIN_HOOK_TIMEOUT_SECONDS` (30 s) and records a timeout result | [`plugin_base.py`](../../eostudio/plugins/plugin_base.py) | not verified ([`tests/unit/test_plugins.py`](../../tests/unit/test_plugins.py) does not exercise the time limit) |
| Prompt input handling before model calls | `sanitize_input` and `check_pii` applied to user messages by `LLMClient._sanitize_messages` | [`llm_client.py`](../../eostudio/core/ai/llm_client.py) | not verified |
| No device programming verb | `EbuildBackend` translates only `build`, `test`, `clean`, `monitor` and `configure` | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) | [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) |
| No self-approval rule for engineering agents | "The implementer must not act as the approving reviewer" | [`AGENTS.md`](../../AGENTS.md), [`.ai/reviewer.md`](../../.ai/reviewer.md), [`.ai/release.md`](../../.ai/release.md) | not applicable (process rule) |
| Security scanning features for user code | SAST patterns, dependency and secret scanning helpers offered to users of the IDE | [`eostudio/core/security/hardening.py`](../../eostudio/core/security/hardening.py), [`eostudio/core/devtools/security.py`](../../eostudio/core/devtools/security.py) | [`tests/unit/test_security_hardening.py`](../../tests/unit/test_security_hardening.py) |

These are descriptions of what the code does, not claims about the strength of any control.

## Controls the design requires

Design requirements for EoStudio, phrased generically:

1. **Draft authority only** ([ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md) decision 1; end-to-end flow authority table). Drafts and previews are labelled unapproved. EoStudio never calls protected generators, never restores protected output from cache, never signs, never programs devices and never holds release keys. Gate denial tests live with ebuild (EB:B02a).
2. **No route from engineering tools to device control** ([ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) decision 2). An engineering debugger or tool has no direct path to a HAL or actuator.
3. **Draft, validation and generation boundary** (EI07). Read-only local draft and remix; no hidden remote execution; immutable evidence in the validation workspace; re-authorisation before protected output or cache, with byte binding.
4. **EC13 bridge semantics** (contract index; EB:B10). Any web, local or worker bridge EoStudio produces carries allowed origin, session and project, manifest digest, operation, target, quota, expiry and cancellation, and has negative tests for a cross-origin unauthorised command, a path escape and a data upload without consent.
5. **Web Lab route** (EB:B10; OD-3). Its own content security policy and WASM MIME type, no analytics tags, safe import and explicit upload consent; remix and export only for designs EI03 marks redistributable.
6. **Read-only detection** ([ADR-202](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-202-product-envelope-references-native-project-files.md) decision 5). Detection never executes project scripts; overlays are opt-in and previewed as a source diff.
7. **CI identity** (EI18; end-to-end flow authority table). Pull-request CI builds untrusted contributions only after an approving review and never has access to signing keys or release tokens.
8. **Engineering agents** (register V1034, HW32; flow F31). Agent work is logged and tied to a branch owner; CI artifacts come from an identity independent of the agent; no agent approves its own change or signs.
9. **Engineering plane stays off devices** ([ADR-201](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-201-engineering-planes-separate-from-runtime-layers.md) decision 3). No EoStudio component runs on a deployed device.
10. **Identity delegated to eSec** ([ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) decision 8). No repository-local identity authority is used in an EoS profile.
11. **Profile admission** (adoption map security rule; [ADR-207](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-207-runtime-domains-trust-zones-and-local-control-authority.md) decision 9). A component enters an EoS profile only after its security review is complete.

## Current state

EoStudio is a local Z5 engineering tool. It holds no signing or hardware authority. The controls present are the ebuild argv translation, read-only detection, keychain credential storage, and the CI scanners and review rules listed above.

## Target state (v10.2.1)

EoStudio keeps draft-only authority while gaining the PhysicalAI-CAD workspace (EI25) and the EC13 bridge (EB:B10, EI07), each built to the requirements above, with CI inside the organisation allowlist and approval gate (EI18) and a reference record for ADR-205 in `decisions/`.

## Gaps that are not security findings

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No reference record for ADR-205 (or ADR-201, ADR-202, ADR-204) | No `decisions/` directory at e99e637 | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) |
| CI is not yet on the organisation allowlist, workflow guard and approval gate | [`.github/workflows/`](../../.github/workflows/) (13 files); [`ci.yml`](../../.github/workflows/ci.yml) | [EoStudio#146](https://github.com/embeddedos-org/EoStudio/issues/146), EI18 ([.github#58](https://github.com/embeddedos-org/.github/issues/58)) |
| The EC13 bridge and its required negative tests do not exist yet | No bridge module under [`eostudio/`](../../eostudio/); contract index EC13 | EB:B10 ([EoStudio#148](https://github.com/embeddedos-org/EoStudio/issues/148)) |
| The EoS display backend and the hosted enterprise deployment have no zone (ADR-207) | [`eos_backend.py`](../../eostudio/platform/eos_backend.py), [`enterprise/`](../../enterprise/) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| `AuthManager` models a local identity authority, while identity belongs to eSec (ADR-207 decision 8, register K02) | [`auth.py`](../../eostudio/core/enterprise/auth.py) | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see [COMPONENT-DESIGN.md](COMPONENT-DESIGN.md#gaps)) |
| flow F31 has no negative test, and register V1034's agent work log and branch ownership do not exist | [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py); register V1034 | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see [README.md](README.md#gaps)) |
| No SBOM or provenance record for EoStudio releases | No SBOM job in [`.github/workflows/`](../../.github/workflows/) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) |
