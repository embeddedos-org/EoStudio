# EoStudio: Execution flow

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Entry points

| Entry point | Defined in | What starts |
| --- | --- | --- |
| Console script `EoStudio` | [`pyproject.toml`](../../pyproject.toml) `[project.scripts]` → `eostudio.cli.main:cli` | `click` group with 42 top-level command names (static count) |
| `python -m eostudio.cli.main` | `main()` in [`eostudio/cli/main.py`](../../eostudio/cli/main.py) | Same CLI; used as the container command in [`Dockerfile`](../../Dockerfile) |
| `EoStudio launch [--editor NAME] [--theme dark\|light]` | `launch` in [`eostudio/cli/main.py`](../../eostudio/cli/main.py) | `EoStudioApp(editor, theme).run()` in [`eostudio/gui/app.py`](../../eostudio/gui/app.py) |
| Python library calls | [`eostudio/codegen/`](../../eostudio/codegen/), [`eostudio/formats/`](../../eostudio/formats/), [`eostudio/core/devtools/build_system.py`](../../eostudio/core/devtools/build_system.py) | Generators, exporters and `BuildSystemManager(path).build()` as documented in [`README.md`](../../README.md) |
| Servers, when started from Python | `WebBackend.init()` in [`web_backend.py`](../../eostudio/platform/web_backend.py); `WebDashboard.start()` in [`dashboard.py`](../../eostudio/core/ui/dashboard.py) | WebSocket canvas stream (default port 8765); HTTP dashboard (default port 7777) |

CLI command status, from [`README.md`](../../README.md) "Status" (the README is the repository's own record; this document did not run the commands):

| Status | Commands |
| --- | --- |
| Listed as failing with `ModuleNotFoundError` or `ImportError` (17) | `export`, `codegen`, `new`, `ide`, `uml-codegen`, `simulate`, `dbgen`, `teach`, `react-motion`, `generate-ui`, `design-system`, `screenshot-to-ui`, `promo`, `prototype`, `palette`, `spec`, `ui-kit` |
| Listed as failing with `AttributeError` or `TypeError` (14) | `ask`, `ai`, `build`, `lint`, `init`, `config`, `scaffold`, `deploy`, `db`, `remote`, `profile`, `api`, `collab`, `security` |
| Not listed as failing (11); working status not verified | `launch`, `test`, `docker`, `update`, `release-video`, `agent`, `complete`, `workspace`, `plugin`, `voice`, `query` |

The organisation design says "about 33 of its 43 CLI commands crash (EOSTUDIO-05)". The static count at e99e637 is 38 `@cli.command()` definitions in `main.py` plus six `add_command` registrations from [`enhanced_commands.py`](../../eostudio/cli/enhanced_commands.py), of which `agent` and `plugin` replace commands of the same name, giving 42 names.

## Main sequence diagrams

Building an ebuild project from Python (current state; the `EoStudio build` command does not reach this path, see [Gaps](#gaps)).

```mermaid
sequenceDiagram
  participant U as User code
  participant M as BuildSystemManager
  participant B as EbuildBackend
  participant E as ebuild process
  U->>M: build(target)
  M->>M: detect(): build.yaml found, EBUILD
  M->>B: execute(command, config)
  B->>B: validate verb and flags, build argv
  alt not translatable
    B-->>M: raise EbuildBackendError
  else valid argv
    B->>E: subprocess.run(argv, timeout 600 s)
    E-->>B: exit status, stdout, stderr
    B-->>M: BuildResult(success, errors, warnings, artifacts)
  end
  M-->>U: BuildResult
```

Running the coding agent (current state; `EoStudio agent TASK --auto-commit`, [`enhanced_commands.py`](../../eostudio/cli/enhanced_commands.py), [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py)).

```mermaid
sequenceDiagram
  participant U as User
  participant C as agent_cmd
  participant A as AgenticCoder
  participant R as MultiModelRouter
  participant W as Workspace files
  participant G as git
  U->>C: EoStudio agent TASK
  C->>A: run(task)
  A->>R: plan subtasks
  R-->>A: AgentPlan
  loop each SubTask
    A->>W: create or edit file
  end
  A->>W: run project tests (120 s)
  alt tests fail
    A->>R: request fixes
    A->>W: write fixes
  end
  opt auto_commit
    A->>G: git add, git commit
  end
  A-->>C: AgentResult (in memory)
```

Starting the desktop application (current state).

```mermaid
sequenceDiagram
  participant C as EoStudio launch
  participant A as EoStudioApp
  participant P as platform.get_backend()
  participant PM as PluginManager
  C->>A: EoStudioApp(editor, theme).run()
  A->>P: detect platform, pick backend
  P-->>A: DisplayBackend (Tkinter, web, macOS, EoS)
  A->>A: create_window(1280 x 800)
  A->>PM: discover() ~/.EoStudio/plugins, load, activate
  PM-->>A: active plugins (failures logged)
  A->>A: EditorManager.open_editor(name or 3d)
  A->>A: frame loop: draw toolbar, status bar
```

## Build, test and release flow

Workflows at e99e637 in [`.github/workflows/`](../../.github/workflows/), compared with the organisation allowlist (`ci.yml`, `pr-policy.yml`, `codeql.yml`, `scorecard.yml`, `scheduled.yml`, `release.yml`, `docs.yml`; `governance/workflows.json` in the `.github` repository):

| Workflow | Trigger | Jobs | On the allowlist |
| --- | --- | --- | --- |
| [`ci.yml`](../../.github/workflows/ci.yml) | push and PR to `master`/`main`, dispatch | `lint` (ruff, ruff format, mypy), `test` (3 OS × Python 3.10 to 3.12), `coverage` (fail under 35 %), `security` (pip-audit, bandit) | Yes |
| [`codeql.yml`](../../.github/workflows/codeql.yml) | push, PR, weekly | CodeQL | Yes |
| [`scorecard.yml`](../../.github/workflows/scorecard.yml) | push, weekly, dispatch | OSSF Scorecard | Yes |
| [`release.yml`](../../.github/workflows/release.yml) | tags `v*.*.*`, dispatch | Calls `embeddedos-org/ebuild/.github/workflows/_reusable-orchestrator.yml@v1` | Yes |
| [`linked-issue.yml`](../../.github/workflows/linked-issue.yml), [`auto-assign.yml`](../../.github/workflows/auto-assign.yml) | PR events | `policy` (calls `.github` `linked-issue-policy.yml` by commit SHA); `assign` | No (target `pr-policy.yml`) |
| [`nightly.yml`](../../.github/workflows/nightly.yml), [`weekly.yml`](../../.github/workflows/weekly.yml) | cron `0 2 * * *` and `0 6 * * 1`, dispatch | `test` and `report`; `full-test` and `report` | No (target `scheduled.yml`) |
| [`book-build.yml`](../../.github/workflows/book-build.yml), [`video-build.yml`](../../.github/workflows/video-build.yml), [`deploy-pages.yml`](../../.github/workflows/deploy-pages.yml) | push on paths (`docs/book/**`, `promo/**`, `docs/site/**`), tags, release, dispatch | `validate`, `build-pdf`, `attach-to-release`, `dev-release`, `summary`; `render-video`; `deploy` | No (target `docs.yml`). `book-build.yml` and `video-build.yml` publish to GitHub releases with `softprops/action-gh-release@v2` |
| [`release-video.yml`](../../.github/workflows/release-video.yml), [`sync-release-branch.yml`](../../.github/workflows/sync-release-branch.yml) | tags, dispatch | `generate-video`; `sync` (force-moves the `release` branch to the tagged commit) | No (target `release.yml`) |

```mermaid
flowchart LR
  pr["Pull request"] --> ci["ci.yml: lint, test, coverage, security"]
  pr --> pol["linked-issue.yml, auto-assign.yml"]
  push["Push to master"] --> ci
  push --> codeql["codeql.yml, scorecard.yml"]
  tag["Tag v*.*.*"] --> rel["release.yml → ebuild orchestrator @v1"]
  tag --> rv["release-video.yml"]
  tag --> sync["sync-release-branch.yml"]
  cron["Schedule"] --> sched["nightly.yml, weekly.yml"]
```

Observed state of the flow (read with `gh` on 2026-12-15; GitHub data, not repository files):

- The `CI` run for e99e637 on `master` concluded **success**.
- The latest GitHub release is `v1.9.0`; the repository has tags up to `v3.0.1`; [`pyproject.toml`](../../pyproject.toml) says `3.1.0`, which has no tag. The five most recent `Release` workflow runs (May 2026) concluded **failure**. No release of the current version is verified.
- `ci.yml` does not call the organisation workflow guard or approval gate.
- `release.yml` calls `embeddedos-org/ebuild/.github/workflows/_reusable-orchestrator.yml@v1`, but `embeddedos-org/ebuild` has no `v1` ref and no `.github/workflows/_reusable-orchestrator.yml` on its default branch (GitHub API returned 404 for both on 2026-12-15).

## Place in the end-to-end flow

| Stage | EoStudio's role in the design | Current state |
| --- | --- | --- |
| Stage 1: intent and discovery | Desktop workspace and editor; Web Lab entry (EB:B10, EI07, G2); EC13 | CLI largely broken (EOSTUDIO-05); PhysicalAI-CAD and Web Lab do not exist |
| Stage 2: engineering plan (EP0 to EP3) | EP0 experience layer; consumer of the EC05 plan | `EbuildBackend` runs ebuild verbs; no plan is consumed |
| Stage 3: hardware design and validation | Draft editing and preview only; holder of the "draft editing and preview" authority (zone Z5) | Hardware editor and firmware generators exist with no validation hand-off |
| Stage 4: native build (EP4) | Calls ebuild for embedded targets (EI21) | `BuildSystemManager` dispatches over 17 build systems with a Make fallback |
| Stage 5: verification (EP5) | Shows EC06 receipts from EoSim and native tests; produces none | `BuildResult` and `TestSuite` are local objects; the EoSim bridge is a stub |
| Stage 7: release (EP6), independent tool scope | EoStudio's own release: tag-equals-version, checksums, SBOM, provenance, independent signature (ADR-204 decision 4; EI27) | `release.yml` delegates to a reusable workflow absent at `@v1`; two other workflows publish to releases |
| Stage 12: feedback and change | Issues, triage and revised plans for EoStudio | Linked-issue policy on pull requests ([`linked-issue.yml`](../../.github/workflows/linked-issue.yml)) |
| Stages 6, 8, 9, 10, 11 | None (composition and runtime plane) | Not applicable |

## Place in diagrams 05, 07 and 08

| Diagram | Node or lane | EoStudio's place | Current state |
| --- | --- | --- | --- |
| `diagrams/05-build-dag.mmd` (build DAG) | None; requests enter at RES "Resolve project + target + exact lock" | EoStudio is the EP0 client that asks ebuild to resolve, build and test; it adds no node to the DAG, and its own generators must not become a parallel FW or CAD path (EI21, EI07) | `EbuildBackend` calls `ebuild build`, `test`, `clean`, `monitor` and `configure`; no plan or lock is requested ([`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py)); `FirmwareGenerator` writes firmware build files outside the DAG |
| `diagrams/07-update-feedback.mmd` (update and feedback loop) | ISSUE, PLAN, TEST, APPROVE | EoStudio's own changes run the loop up to APPROVE; STAGE to COMMIT concern device updates and do not apply to an engineering tool | Issues with a linked-issue policy ([`linked-issue.yml`](../../.github/workflows/linked-issue.yml)); tests in [`ci.yml`](../../.github/workflows/ci.yml); review requested through [`CODEOWNERS`](../../CODEOWNERS) (branch-protection settings not verified); no release signature step (stage 7 below) |
| `diagrams/08-qualification-lanes.mmd` (qualification lanes) | B4 "EB:B09 and EB:B10: enclosure and Web Lab, proposed"; P11 "EI11a"; G6 | Web Lab (EB:B10) enters the G6 pilot through B4; EoStudio co-owns the EI11a pilot and the EI11b G6 publishing | Not implemented: no Web Lab, no PhysicalAI-CAD, no pilot evidence in this repository |

```mermaid
flowchart LR
  subgraph d05["Diagram 05 build DAG"]
    res["RES: resolve project, target, lock (ebuild)"]
    fw["FW: firmware native build"]
    verify["VERIFY: test suites and manifests"]
  end
  subgraph d07["Diagram 07 loop for EoStudio itself"]
    issue["ISSUE: linked issue"]
    plan["PLAN"]
    test["TEST: ci.yml"]
    approve["APPROVE: code-owner review"]
  end
  subgraph d08["Diagram 08 lanes"]
    b4["B4: EB:B10 Web Lab (proposed)"]
    p11["P11: EI11a pilot"]
    g6["G6 pilot"]
  end
  eostudio["EoStudio EP0"] -->|"ebuild CLI argv"| res
  res --> fw
  fw --> verify
  issue --> plan
  plan --> test
  test --> approve
  b4 --> g6
  p11 --> g6
  eostudio -.->|"not implemented"| b4
  eostudio -.->|"co-owner"| p11
```

## Current state

- The CLI is the main entry point but most commands do not work ([`README.md`](../../README.md)); the CLI tests check `--help` and `--version` output plus the `test` and `release-video` commands ([`tests/integration/test_project.py`](../../tests/integration/test_project.py), [`tests/unit/test_cli_test_command.py`](../../tests/unit/test_cli_test_command.py), [`tests/integration/test_release_video.py`](../../tests/integration/test_release_video.py)).
- The `build` command calls `manager.detect(path)` while `BuildSystemManager.detect()` takes no path argument, which matches the README's "TypeError" listing ([`eostudio/cli/main.py`](../../eostudio/cli/main.py), [`build_system.py`](../../eostudio/core/devtools/build_system.py)).
- `run_all_tests.py` is a local runner that calls `unittest` discovery on four test directories ([`run_all_tests.py`](../../run_all_tests.py)); CI uses `pytest` instead.

## Target state (v10.2.1)

- **CLI smoke test** over every command with `CliRunner`; broken commands fixed or hidden (adoption map action, EOSTUDIO-05).
- **Journey A in EoStudio** follows ADR-204: discover, doctor, read-only detect, user choice where ambiguous, overlay and plan preview, native build and test with visible native commands and logs ([ADR-204](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-204-two-entry-journeys-and-three-release-scopes.md) decision 1).
- **Embedded builds through ebuild adapters** with no silent fallback (EI21).
- **Workflows inside the allowlist**, with `ci.yml` calling the reusable workflow guard and pull-request CI/CD behind the approval gate (EI18; [EoStudio#146](https://github.com/embeddedos-org/EoStudio/issues/146)).
- **Independent tool release scope** for EoStudio: component contract, native fixture, security and tests, exact supported hosts and operations, signed release ([ADR-204](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-204-two-entry-journeys-and-three-release-scopes.md) decision 4). Signing is done by an independent signer, never by the build tool ([ADR-205](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-205-separate-draft-evidence-generation-signing-and-field-authority.md)).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| No CLI smoke test that invokes every command; 31 commands are listed as failing | [`README.md`](../../README.md) "Status"; [`tests/integration/test_project.py`](../../tests/integration/test_project.py) `TestCLISmokeTests` checks help output only | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) (EOSTUDIO-05) |
| `EoStudio build` cannot reach the ebuild routing | `build` in [`eostudio/cli/main.py`](../../eostudio/cli/main.py) passes a path to `detect()`; README "Building EmbeddedOS projects" | [EoStudio#151](https://github.com/embeddedos-org/EoStudio/issues/151) (EOSTUDIO-05) |
| Nine of 13 workflow files are outside the organisation allowlist; `ci.yml` calls neither the workflow guard nor the approval gate | [`.github/workflows/`](../../.github/workflows/) listing; [`ci.yml`](../../.github/workflows/ci.yml) | [EoStudio#146](https://github.com/embeddedos-org/EoStudio/issues/146), EI18 ([.github#58](https://github.com/embeddedos-org/.github/issues/58)) |
| No release of the current package version; latest GitHub release `v1.9.0` against package `3.1.0`; recent `Release` runs failed; release titles include "Production Ready" (`v1.4.0`) and "All Tests Passing" (`v1.9.0`) | [`pyproject.toml`](../../pyproject.toml) `version`; `gh release list` and `gh run list --workflow release.yml` on 2026-12-15 | EI16 ([.github#57](https://github.com/embeddedos-org/.github/issues/57)) for release titles; EI27 ([.github#60](https://github.com/embeddedos-org/.github/issues/60)) and [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) for the release path |
| More than one workflow publishes to GitHub releases (`book-build.yml` jobs `attach-to-release` and `dev-release`, `video-build.yml`), besides `release.yml`; EI27 allows exactly one release path | [`book-build.yml`](../../.github/workflows/book-build.yml), [`video-build.yml`](../../.github/workflows/video-build.yml) (`softprops/action-gh-release@v2`) | EI27 ([.github#60](https://github.com/embeddedos-org/.github/issues/60)) |
| The coding agent can commit to the user's repository, and register V1034 asks for agent work logs and branch ownership; neither exists | `_commit` in [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py); register V1034 | tracked in [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154) (see [README.md](README.md#gaps)) |
| `release.yml` calls a reusable workflow that does not exist at the referenced ref | [`release.yml`](../../.github/workflows/release.yml); GitHub API 404 for ebuild ref `v1` and for `_reusable-orchestrator.yml` on 2026-12-15 | EI18 ([.github#58](https://github.com/embeddedos-org/.github/issues/58)): "reusable calls point at workflows that exist" |
| End-to-end stage 4 expects EoStudio to call ebuild for embedded targets only; the dispatcher still runs other build systems | [`build_system.py`](../../eostudio/core/devtools/build_system.py) | EI21 ([eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140)) |
