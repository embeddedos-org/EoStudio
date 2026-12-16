# EoStudio: Error handling

- Status: Proposed
- Last verified against: master at e99e637
- Organisation design: EoS v10.2.1 (`.github/docs/ecosystem/`)

## Error model and codes

EoStudio has no repository-wide error-code scheme. Errors are Python exceptions or result objects:

| Mechanism | Where | Meaning |
| --- | --- | --- |
| `EbuildBackendError(RuntimeError)` | [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) | A `BuildConfig` or command string cannot be translated into a real `ebuild` invocation (wrong build system, unknown verb or flag, unparsable string, missing board). Raised before any process starts ("fail-closed" in the module docstring); covered by `TestEbuildBackendFailsClosed` in [`tests/unit/test_ebuild_backend.py`](../../tests/unit/test_ebuild_backend.py) |
| `BuildResult.success = False` with `errors` | [`build_system.py`](../../eostudio/core/devtools/build_system.py), [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) | Non-zero exit, timeout, executable not found, or other `OSError`. Error lines are those whose text contains "error" |
| `GitError` | [`git_integration.py`](../../eostudio/core/ide/git_integration.py) | Git command failures |
| `EosDisplayError` | [`eos_display.py`](../../eostudio/platform/eos_display.py) | EoS display backend failures |
| `ValueError` | for example `EoStudioProject.export` in [`project.py`](../../eostudio/formats/project.py); `FirmwareGenerator` in [`codegen/hardware.py`](../../eostudio/codegen/hardware.py) | Unsupported format, missing mesh argument, unsupported target OS |
| `NotImplementedError` | `EoSimBridge.run_simulation` in [`eosim_bridge.py`](../../eostudio/core/simulation/eosim_bridge.py) | EoSim native backend not available |
| `RuntimeError` from `BackendRegistry.get` | [`eostudio/platform/__init__.py`](../../eostudio/platform/__init__.py) | No display backend available |
| `TimeoutError` from `PluginSandbox.run_with_timeout` | [`plugin_base.py`](../../eostudio/plugins/plugin_base.py) | A plugin hook ran longer than `PLUGIN_HOOK_TIMEOUT_SECONDS` (30); `fire_hook` records `{"error": "timeout", "plugin": id}` and continues with the next plugin |
| `PluginState.ERROR` | [`plugin_base.py`](../../eostudio/plugins/plugin_base.py) | A plugin failed to load or activate |
| `TestStatus` values `passed`, `failed`, `error`, `skipped`, `running`, `pending` | [`testing.py`](../../eostudio/core/devtools/testing.py) | Per-test result from `TestRunner`; `TestSuite.success_rate` is passed over total |
| `AgentStatus` and `AgentState` (`FAILED` among the states) | [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py), [`agent_loop.py`](../../eostudio/core/ai/agent_loop.py) | Agent run state |
| `NotImplementedError` from `LLMClient.chat`; `{"error": "parse error", "raw": ...}` from `chat_json` | [`llm_client.py`](../../eostudio/core/ai/llm_client.py) | The base client has no transport; a model reply that is not JSON |
| `success: False` with `errors` in hook results | [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) | EoSim not installed or the simulation failed; the hardware editor shows both as "FAIL" ([`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py)) |
| Exit status 2 | [`skills/eostudio-kicad/scripts/sch_inventory.py`](../../skills/eostudio-kicad/scripts/sch_inventory.py) | The schematic cannot be parsed ("never guess") |
| CLI exit status | `test` in [`eostudio/cli/main.py`](../../eostudio/cli/main.py) | Exit 1 when no test framework is detected, when the tool cannot run or times out, or when any test fails or errors; exit 0 otherwise. Other commands rely on `click` defaults and uncaught exceptions |

## Timeouts and retries

| Operation | Timeout | Retry | Where |
| --- | --- | --- | --- |
| Generic build command | 600 s | None | `BuildSystemManager._run` in [`build_system.py`](../../eostudio/core/devtools/build_system.py) |
| ebuild invocation | 600 s default (`timeout_s`) | None | `EbuildBackend` in [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py) |
| Test framework process | 300 s default | None | `TestRunner._exec` in [`testing.py`](../../eostudio/core/devtools/testing.py) |
| Plugin hook | 30 s (`PLUGIN_HOOK_TIMEOUT_SECONDS`) | None | [`plugin_base.py`](../../eostudio/plugins/plugin_base.py) |
| eOffice requests | 3 s health check, 30 s POST, 10 s GET | None | [`eoffice_plugin.py`](../../eostudio/plugins/eoffice_plugin.py) |
| Plugin catalog and install | 10 s catalog fetch; 120 s package install; 60 s Git clone | None | [`marketplace.py`](../../eostudio/plugins/marketplace.py) |
| Local model call (Ollama) | 60 s | None | [`multi_model_router.py`](../../eostudio/core/ai/multi_model_router.py) |
| Coding agent | 120 s per test run | Fix loop after failing tests | [`agentic_coder.py`](../../eostudio/core/ai/agentic_coder.py) |
| Git commands | 120 s | None | [`git_integration.py`](../../eostudio/core/ide/git_integration.py) |
| Language-server shutdown | 5 s wait, then 2 s, reader join 3 s | None | [`language_server.py`](../../eostudio/core/ide/language_server.py) |

No operation retries automatically, except the coding agent's fix loop, which asks the model for fixes after failing tests. No operation supports cancellation from the caller other than the timeout.

## Pass, fail and not run

[ADR-208](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-208-typed-evidence-per-target-operation-and-artifact.md) decision 3: an unexpected timeout, missing tool, unavailable, skipped, stale, incomplete or inconclusive result is never a pass; a stub is never a pass.

Current behaviour:

```mermaid
flowchart TD
  start["Build or test request"] --> tr{"Translatable to ebuild argv?"}
  tr -->|"no"| err["EbuildBackendError raised; nothing runs"]
  tr -->|"yes, or generic system"| run["Run process with timeout"]
  run -->|"timeout"| f1["success False, error text"]
  run -->|"executable missing"| f2["success False, error text"]
  run -->|"exit non-zero"| f3["success False, error lines"]
  run -->|"exit zero"| ok["success True"]
  f1 --> same["Same BuildResult shape: not typed as timeout, not run or fail"]
  f2 --> same
  f3 --> same
```

- **Good:** a timeout, a missing executable or an `OSError` is reported as `success=False` in both build paths, never as success ([`build_system.py`](../../eostudio/core/devtools/build_system.py), [`ebuild_backend.py`](../../eostudio/core/devtools/ebuild_backend.py)). The `test` command treats "no framework detected" as exit 1 ([`eostudio/cli/main.py`](../../eostudio/cli/main.py)).
- **Not typed:** `BuildResult` has only a boolean, so fail, timeout and not run cannot be told apart except by reading the error text. ADR-208 decision 2 requires the result values pass, fail, blocked, not run, unsupported and cancelled, and separate fields for exit status, completeness and expected versus unexpected timeout (EC06).
- **Masked in CI:** the scheduled test jobs run `python -m pytest tests/ -v --tb=short || true`, so a failing suite still ends the step successfully ([`nightly.yml`](../../.github/workflows/nightly.yml) line 32, [`weekly.yml`](../../.github/workflows/weekly.yml) line 32). The required `ci.yml` jobs do not mask test results ([`ci.yml`](../../.github/workflows/ci.yml)).
- **Not run shown as FAIL:** when the `eosim` package is missing, `EoSimPlugin` returns `success: False` and the hardware editor prints "FAIL", so "not run" and "failed" look the same ([`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py), [`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py)).
- **Placeholder suites count as passes:** [`tests/functional/test_functional_e2e.py`](../../tests/functional/test_functional_e2e.py) and [`tests/simulation/test_emulation_simulation.py`](../../tests/simulation/test_emulation_simulation.py) assert constants (for example `self.assertTrue(True)`) or time a no-op statement, and import no `eostudio` module, yet `ci.yml` runs them with the rest of `tests/` and counts them as passed. [`tests/performance/README.md`](../../tests/performance/README.md) already treats an empty suite as a gap, not a pass.
- **Silent degradation:** `EoSimPlugin` falls back to a built-in platform list when the `eosim` package is missing ([`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py); [EoStudio#44](https://github.com/embeddedos-org/EoStudio/issues/44)); `WebBackend` runs in "queue-only mode" when `websockets` is not installed ([`web_backend.py`](../../eostudio/platform/web_backend.py)).

## Recovery and rollback

- No rollback mechanism exists. `EoStudioProject.save` writes the target file in place ([`project.py`](../../eostudio/formats/project.py)); there is no backup copy or atomic replace.
- `EoStudioApp` catches plugin load and activation failures, logs a warning and continues without the plugin; project load and save failures are logged and return `False` ([`eostudio/gui/app.py`](../../eostudio/gui/app.py)).
- Builds leave whatever the native tool or ebuild wrote; EoStudio does not stage or clean outputs after a failure.

## Logging

- Modules use the standard `logging` library with per-module loggers (`logging.getLogger(__name__)`), and a separate `eostudio.security` logger in [`plugin_base.py`](../../eostudio/plugins/plugin_base.py) and [`llm_client.py`](../../eostudio/core/ai/llm_client.py).
- The repository does not configure logging handlers or levels for the application; output depends on the caller's configuration.
- Build output is returned in `BuildResult.output` (combined stdout and stderr) rather than written to a log file.

## Current state

Exceptions and boolean results, two 600 s build timeouts, a 300 s test timeout, no retries, no typed results, no rollback. Failures are never reported as success in the build paths; scheduled CI jobs mask test failures.

## Target state (v10.2.1)

- **Typed results (ADR-208, EC06).** Build and test results distinguish pass, fail, blocked, not run, unsupported and cancelled, with native exit status, completeness and expected versus unexpected timeout. EoStudio displays the EC05 and EC06 records produced by ebuild and test owners rather than inventing its own.
- **No silent fallback (EI21).** An embedded target that cannot be routed through an ebuild adapter fails with a diagnostic; it does not fall back to Make.
- **Never pass on missing evidence (EI18).** Required jobs use no `continue-on-error` and no `|| true`.
- **Drafts never become authorisation (ADR-205).** A blocked validation leaves the work as a local, clearly unapproved draft ([ADR-204](https://github.com/embeddedos-org/.github/blob/master/decisions/ADR-204-two-entry-journeys-and-three-release-scopes.md) decision 2).

## Gaps

| Gap | Evidence | Tracked by |
| --- | --- | --- |
| Scheduled test jobs mask failures with `\|\| true` | [`nightly.yml`](../../.github/workflows/nightly.yml) line 32; [`weekly.yml`](../../.github/workflows/weekly.yml) line 32 | EI18 ([.github#58](https://github.com/embeddedos-org/.github/issues/58)), [EoStudio#146](https://github.com/embeddedos-org/EoStudio/issues/146) |
| Build and test results are boolean, not typed as ADR-208 requires | `BuildResult` in [`build_system.py`](../../eostudio/core/devtools/build_system.py) | [EoStudio#154](https://github.com/embeddedos-org/EoStudio/issues/154), EI28 ([.github#61](https://github.com/embeddedos-org/.github/issues/61)) |
| Embedded projects without `build.yaml` fall back to Make instead of failing with a diagnostic | `detect()` in [`build_system.py`](../../eostudio/core/devtools/build_system.py) | EI21 ([eOffice#140](https://github.com/embeddedos-org/eOffice/issues/140)) |
| Placeholder test suites that exercise no `eostudio` code are counted as passes in CI | [`tests/functional/test_functional_e2e.py`](../../tests/functional/test_functional_e2e.py), [`tests/simulation/test_emulation_simulation.py`](../../tests/simulation/test_emulation_simulation.py); `pytest tests/` in [`ci.yml`](../../.github/workflows/ci.yml) | EI28 ([.github#61](https://github.com/embeddedos-org/.github/issues/61)) |
| A simulation that did not run is shown as "FAIL", not "not run" | `_sim` in [`hardware_editor.py`](../../eostudio/gui/editors/hardware_editor.py); fallbacks in [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) | EI28 ([.github#61](https://github.com/embeddedos-org/.github/issues/61)) |
| EoSim integration degrades silently to a built-in platform list | [`eosim_plugin.py`](../../eostudio/plugins/eosim_plugin.py) | [EoStudio#44](https://github.com/embeddedos-org/EoStudio/issues/44) |
