# Changelog

## [Unreleased]

### Fixed
- **`EoStudio voice` says which editor command it recognised**: for an editor
  command it printed only the command type, the intent and the confidence.
  Several commands share an intent, so `voice "undo"` and `voice "redo"`
  printed the same three lines, as did `zoom in`, `zoom out` and `reset zoom`,
  and `voice "go to line 42"` did not print the line number. A `Value:` line
  now follows with the text that was matched, in lower case (`Value: redo`,
  `Value: 42`). Dictation, design commands and questions print what they did
  before (`eostudio/cli/enhanced_commands.py`).
- **Web Launchpad ESP32 C export builds and runs**: the exported project used
  EoS's root CMake build, which is not an ESP32 build, did not link the maths
  library, and its README gave an `ebuild` command that cannot build it. It now
  wraps EoS's `sim/qemu_esp32` image build and prints the commands to build,
  flash and simulate it. Printed numbers appear (newlib-nano's float support is
  linked). A program that finishes now idles instead of ending in
  `EOS FATAL code=6` (`web/launchpad/js/cgen.js`).
- **`EoStudio plugin search --category` names the categories it accepts**: the
  option took any text and passed it to `PluginCategory`, so `--category AI`
  or a category that does not exist ended in a `ValueError` traceback, and
  `--help` did not say which names are valid. The option now lists the ten
  categories in `--help`, ignores case, and answers any other name with a
  usage error. An empty value still means no filter (`eostudio/cli/enhanced_commands.py`).
- **`EoStudio voice --language javascript` prints JavaScript**: only the
  function template had a JavaScript form, so a dictated class, import,
  `print`, `for` loop, `if`, `return` or assignment came out as Python
  (`voice "print total" --language javascript` printed `print(total)`). These
  seven now use the same text as the TypeScript templates, which is valid
  JavaScript. Rust still has only the function template, and any other
  language name still gets the Python text
  (`eostudio/core/ai/voice_to_code.py`).
- **Spring sampling includes the last frame**:
  `SpringSimulator.sample()`, `evaluate()` and `estimated_duration()` added
  `1 / fps` to a float clock and compared it with the requested time. The sum
  drifts, so the number of steps depended on rounding: `sample(1.0, fps=60)`
  returned 60 frames ending at 0.983 s instead of 61 ending at 1.0 s,
  `evaluate(1.0)` took 121 steps at 120 steps per second, and
  `estimated_duration()` could step past `max_time`. The loops now count whole
  steps and compute each frame time from its index
  (`eostudio/core/animation/spring.py`).
- **`EoStudio workspace health` lists untested modules the same way wherever the workspace is kept**:
  the check for modules without tests looked for "test" and for each module's
  name in the full path of every file. A workspace under a folder such as
  `latest/` or `tests/` was reported with no untested modules and a higher
  score, and a folder named like a module made that module count as tested.
  The paths are now compared from the workspace folder down
  (`eostudio/core/ai/workspace_intelligence.py`).
- **Device trees for Cortex-A and RISC-V boards have valid `reg` values**:
  `DeviceTreeGenerator` wrote every `reg` entry as one address cell and one
  size cell. The Cortex-A and RISC-V templates set `#address-cells` and
  `#size-cells` to 2, so the memory and peripheral `reg` values were half
  their length and dtc reported `reg_format` warnings (the address was read as
  a 64-bit value and the size was missing), and the CPU node under `/cpus`
  (`#size-cells = <0>`) got a size cell it must not have. Each `reg` entry now
  takes the parent's `#address-cells` and `#size-cells` (2 and 1 when the
  parent sets none, as the Devicetree Specification says); Cortex-M and
  Xtensa memory and peripheral nodes are unchanged
  (`eostudio/codegen/device_tree.py`).
- **`EoStudio workspace search --kind` filters the results**: the command
  accepted `--kind` and ignored it, so `--kind class` listed functions and text
  matches too, and a class behind ten better matches was not listed at all. It
  now lists only the symbols of that kind. The kinds are `function` and
  `class`; the help also named `variable`, which the index does not record, and
  any other name is now a usage error (`eostudio/cli/enhanced_commands.py`,
  `eostudio/core/ai/workspace_intelligence.py`).
- **Dragging a timeline keyframe onto another one keeps hold of it**: while a
  keyframe was dragged, `TimelineWidget` found it again by its time. When
  another keyframe of the track was at that time, the widget could take that
  one instead, and the rest of the drag moved it. Every track that starts at
  0 s had this when its next keyframe was dragged to the start. The widget now
  follows the keyframe itself (`eostudio/gui/widgets/timeline.py`).
- **Memory profiling runs the script**:
  `Profiler.profile_memory_python()` passed its tracemalloc wrapper to
  `python -c` as one line joined with `;`. A `for` loop cannot follow a `;`,
  so the child process stopped with a SyntaxError before running the script,
  and every result came back empty (no samples, peak 0 MB). The wrapper now
  has one statement per line, and runs the script as `__main__` so code under
  `if __name__ == "__main__":` is profiled too
  (`eostudio/core/devtools/profiler.py`).
- **`EoStudio complete --line` reports a line that is not in the file**: a line
  past the end stopped the command with an `IndexError` traceback, `--line 0`
  completed at the end of the file, and a negative line counted from the end.
  Each is now a usage error (`eostudio/cli/enhanced_commands.py`).
- **Git blame names the author of every line**:
  `git blame --porcelain` prints a commit's `author` and `author-time` lines
  only the first time that commit appears in the output. `GitIntegration.blame()`
  read them per line, so every later line from the same commit came back
  without `author` or `date` (in a file written in one commit, every line but
  the first). The author and date are now kept per commit and filled in for
  each of its lines (`eostudio/core/ide/git_integration.py`).
- **`EoStudio test` counts every Maven test class**:
  `TestRunner` read the counts for a Maven project from the first
  `Tests run:` line in the output. Surefire prints one of those for each test
  class before the module totals, so only the first class was counted: a
  failure in any later class was reported as `Failed : 0` and the command
  exited 0. The counts now come from the module totals (added up across the
  modules of a multi-module build), or from the class lines when there are no
  totals (`eostudio/core/devtools/testing.py`).
- **Saved API collections keep request descriptions**:
  `APIRequest.to_dict()` left out `description`, and `APICollection.from_dict()`
  did not read it, so `APIClient.save_collection()` followed by
  `load_collection()` dropped every request's description, including the ones
  `import_openapi()` fills from the spec. Both now carry it; files saved
  without it still load (`eostudio/core/devtools/api_client.py`).
- **`EoStudio test --file` keeps `go test -v` for Go modules**:
  `TestRunner.run_file()` put the package path in place of the last word of
  `go test -v`, so it ran `go test ./pkg` without `-v`. Without `-v`, `go test`
  prints no line for a passing test, so the Go parser found only the failures:
  a file with two passing tests and one failing test was reported as
  `Passed : 0`, `Failed : 1`. The package path is now added after `-v`
  (`eostudio/core/devtools/testing.py`).
- **Auto-layout space-around and space-evenly keep the gap**:
  `AutoLayout` shared all of the free space around the children and left out
  `gap`, while `to_css()` emits both `gap` and the `justify-content`, so the
  layout disagreed with the CSS it writes. Two 20-wide children in a 100-wide
  `space-around` row with `gap: 8` were placed at 15 and 65; a browser puts
  them at 13 and 67. The gap is now kept between children and only the space
  left after it is shared out, as in flexbox
  (`eostudio/core/ui_flow/auto_layout.py`).
- **Smart diff hunks start on the changed line**:
  `SmartDiff` started each hunk at the first line of its leading context but
  dropped that context, and folded the unchanged lines between nearby changes
  out of the hunk. A change on line 5 was reported as `@@ -2,1 +2,1 @@`, and
  `render_unified()` wrote diffs that do not apply. Each run of changed lines
  is now its own hunk starting at its first changed line, and an empty side
  of a hunk names the line before it, as unified diffs do
  (`eostudio/core/ide/smart_diff.py`).
- **Video compositor layers keep unique ids after a removal**:
  `VideoCompositor.create_layer()` named a new layer `layer_<count>`, so after
  `remove_layer()` the next layer got the id of one still in the composition.
  `remove_layer()` and `move_layer()` then acted on the wrong layer or on both.
  Ids now come from a counter that never goes back and skips ids already in
  use (`eostudio/core/video/compositor.py`).
- **UML class diagrams keep relation multiplicities when loaded**:
  `ClassDiagram.from_dict()` read a relation's source, target, type and label
  but not the `source_multiplicity` and `target_multiplicity` that
  `to_dict()` writes, so a saved `1` to `1..*` composition came back with
  both ends blank. Both are now read back; files without them still load
  with empty multiplicities (`eostudio/core/uml/diagrams.py`).
- **Reversed auto-layouts describe each child in order**:
  `AutoLayout.compute_layout()` with `row-reverse` or `column-reverse`
  returned its boxes in reverse child order, so result `i` held the position
  and size of child `n-1-i`, and `children_constraints[i]` was applied to that
  other child (two children of widths 10 and 20 in a 100-wide `row-reverse`
  came back as `x=70, w=20` then `x=90, w=10`). Result `i` now belongs to
  child `i`, with the first child at the far end
  (`eostudio/core/ui_flow/auto_layout.py`).
- **OBJ export uses the normals it writes**: when a mesh has one normal
  per vertex (for example after `import_stl()` or an STL export, which fill
  them in), `OBJExporter` wrote the `vn` lines but faces as `f a b c`, which
  name no normal, so importers dropped them. Faces now name each corner's
  normal as `f a//a b//b c//c` (`eostudio/formats/obj.py`).
- **Binary STL files whose header starts with `solid` import again**:
  `import_stl()` read only the 80-byte header, so the triangle count that
  rules out the ASCII format was always read as 0, and such files went to
  the ASCII parser and failed with `UnicodeDecodeError`. It now reads the
  84-byte prefix (`eostudio/formats/stl.py`).
- **Design-token colors keep their hex alpha**: `ColorToken.rgba` read only
  `#RGB` and `#RRGGBB`, so a token written as `#RRGGBBAA` or `#RGBA` (valid
  CSS) came back as opaque black `(0, 0, 0, 1.0)`. Both forms are now parsed,
  and the alpha in the value is multiplied by `opacity`
  (`eostudio/core/ui_flow/design_tokens.py`).
- **Overlapping deletes with negative positions do not over-delete**: the
  DELETE/DELETE transform now uses the same lower-bound clamping as text
  application, without modifying the caller's operations.
- **Collaborative editing converges when two deletes overlap**:
  `OTEngine.transform()` turned two concurrent deletes whose ranges overlap
  into two zero-length deletes, so each site kept only its own delete and the
  sites ended with different text (on `abcdef`, deleting `bc` on one site and
  `cde` on the other left `adef` and `abf`). Each transformed delete now
  removes its own range minus the shared part, and both sites end with `af`
  (`eostudio/core/collaboration/realtime_collab.py`).
- **The Rust WebAssembly export imports the types it uses**:
  every `render_...` function in the `src/lib.rs` that `wasm-rust` writes takes
  a `container: &Element`, but the file imported only `web_sys::Document`, so
  no exported project could compile. It now imports `Element` too
  (`eostudio/codegen/wasm.py`).
- **Binary STL export accepts non-ASCII mesh names**: `export_stl_binary()`
  and `STLExporter.export_binary()` encoded the 80-byte header text
  (`EoStudio STL - <mesh name>`) as strict ASCII, so a mesh called `Würfel`
  raised `UnicodeEncodeError` and `export_stl_binary()` left an empty file
  behind. Characters outside ASCII are now written as `?` in the header; the
  geometry is unchanged (`eostudio/formats/stl.py`).
- **Animation fill holds the value a reversed clip ends on**: with
  `fill_mode` forwards, `AnimationClip.evaluate()` always held the last
  keyframe after the clip finished, so a `reverse` clip (or an `alternate`
  clip with an even number of iterations) that had just played down to its
  first keyframe jumped back to its last one. Backwards fill had the same
  problem before the delay ended. Fill now holds the value the last
  iteration ends on, and the value the first iteration starts from
  (`eostudio/core/animation/timeline.py`).
- **Cube, cylinder and cone faces point outward**: `create_cube()`,
  `create_cylinder()` and `create_cone()` listed their triangles clockwise as
  seen from outside, so face normals, `Mesh.compute_normals()` and exported
  STL facets pointed into the solid (a 2 x 2 x 2 cube had a signed volume of
  -8). The faces are now counter-clockwise, like `create_sphere()` and
  `create_torus()` (`eostudio/core/geometry/primitives.py`).
- **`Transform.apply_to_point()` applies the rotation**: it used the scale
  and the position and ignored `rotation`, so a point turned 90 degrees about
  Z came back unrotated. Points are now scaled, rotated, then translated;
  `Quaternion.rotate()` is new (`eostudio/core/geometry/transforms.py`).
- **EoStudio builds now go through ebuild's real CLI** (#24): new
  `eostudio/core/devtools/ebuild_backend.py` (`EbuildBackend`) translates the
  `EBUILD` `BuildConfig` into a real `ebuild` argv — `ebuild build`, `ebuild
  test`, `ebuild clean`, `ebuild monitor`, and `ebuild configure --board` for
  board selection — per ebuild's actual CLI contract, and
  `BuildSystemManager` routes ebuild-typed builds through it instead of
  shelling out command strings. Anything that cannot be translated, including
  previously emitted invalid invocations, now raises `EbuildBackendError`
  fail-closed instead of running a guessed command.
- **`EoStudio test` no longer crashes on start**: it called
  `TestRunner().detect_framework(path)`, `run_all(path)` and
  `run_with_coverage(path)`, but `TestRunner` takes the workspace in its
  constructor and those methods take no path, so every invocation raised
  `TypeError`. The command now builds `TestRunner(path)` and prints the
  coverage percentage from the `CoverageResult` that `run_with_coverage()`
  returns, or `Coverage: not available for <framework>` when the runner read no
  coverage data. A missing test tool (for example no `python` on `PATH`) or a
  timeout prints `Error: could not run <framework> tests: ...` and exits 1, as
  does a directory with no supported test framework. A path that does not
  exist is rejected by the argument check.
- **Prototype conditions match boolean variables**: `x == true` and
  `x == false` compared `str(value)` with the literal, and `str(True)` is
  `"True"`, so a variable set by a toggle action (or loaded from JSON `true`)
  never matched `== true` or `== false`, and `!= true` always passed. Bool
  variables are now compared without case, in both interaction conditions
  and state-machine guards (`eostudio/core/prototyping/interactions.py`,
  `eostudio/core/prototyping/state_machine.py`).
- **A guard that cannot be evaluated blocks its transition instead of
  raising**: `StateMachine._evaluate_guard()` let an unknown operator, a
  malformed condition, a non-string guard (a serialized transition may carry
  one, and it has no `.split()`) or a number too large for `float()` escape
  as an exception from `send_event()`. All four now fail closed and the
  transition does not fire. **Behaviour change:** a prototype that relied on
  one of these guards firing will find that transition blocked; previously it
  either fired or crashed the event (`eostudio/core/prototyping/state_machine.py`).
- **Responsive overrides that only hide a component reach the CSS**:
  `ResponsiveConfig.generate_media_queries()` skipped every override with no
  properties, so an override whose only change is `visibility = False` (hide
  the component at that breakpoint) wrote no media query and the component
  stayed visible. Such an override now writes its media query with the
  `display: none` rule (`eostudio/core/ui_flow/responsive.py`).
- **Sequenced clips wait for every iteration of the clip before them**:
  `AnimationTimeline.sequence()` started each clip one `duration` after the
  previous one, ignoring `iterations`, so a clip after a 3-iteration clip
  started during its second iteration and the two played together. Each clip
  now starts after the previous clip's last iteration plus `gap` (an infinite
  clip still counts as one iteration) (`eostudio/core/animation/timeline.py`).
- **GIF export with `loop=False` plays once**:
  `VideoExporter.export_gif()` added `-loop 0` when `ExportConfig.loop` was
  set and nothing otherwise, but ffmpeg's GIF muxer loops forever by default,
  so every exported GIF looped, `loop=False` (the default) included. The GIF
  command now always passes `-loop`: `0` (forever) when `loop` is set, `-1`
  (play once) when it is not (`eostudio/core/video/export.py`).
- **Code-quality auto-fix adds `: JSX.Element` only in `.tsx` files**:
  `CodeQualityChecker.auto_fix()` gave every exported function without a
  return type a `: JSX.Element` annotation in `.js`, `.jsx` and `.ts` files
  as well. A type annotation is a SyntaxError in JavaScript, so the agent
  loop's auto-fix broke every exported function in the `.js`/`.jsx` files it
  wrote, and in a `.ts` file (which holds no JSX) it gave plain helpers the
  wrong return type. The annotation is now added in `.tsx` files only
  (`eostudio/core/ai/code_quality.py`).
- **GitLab CI export lists job names under `needs`**:
  `PipelineBuilder` names each GitLab job `<stage>:<step>`, but wrote the
  names of the stages a stage depends on under `needs`. GitLab expects job
  names there, so any exported pipeline with a stage dependency was rejected
  as an undefined need. `needs` now lists every job of each stage the stage
  depends on, and `needs: []` when those stages have no jobs
  (`eostudio/core/devtools/cicd.py`).
- **Launchpad: Night light and Radar tick off only when the part really
  switches at the new edge**: both programs write the edge in two "if" blocks,
  one that switches the part on and one that switches it off. The objective
  was met as soon as one of them was changed, although the lamp or the buzzer
  still did not switch on between the old edge and the new one. The check now
  follows the program at readings on both sides of the new edge, by the rules
  of the virtual board, and is met when the mission's own lamp or buzzer is on
  below the edge and off above it. The objective says that both blocks must
  change (`web/launchpad/js/starters.js`).

## [3.1.0] - 2026-05-27

### Added
- **Multi-Model AI Router (`multi_model_router.py`)**: Seamless orchestration across GPT-4.1, GPT-4.1-mini, GPT-4.1-nano, Gemini 2.5 Flash, Claude 3.5 Sonnet, and local Llama3 via Ollama. Features automatic model selection, cost tracking, latency monitoring, and automatic fallback chains.
- **AI Orchestrator (`orchestrator.py`)**: Multi-agent coordination (Planner, Executor, Reviewer, Tester, Debugger, Security, Documenter) with persistent, compressed long-term memory and Codebase RAG (Retrieval-Augmented Generation).
- **Self-Healing Code Engine**: Part of the AI Orchestrator, automatically compiles/tests code, captures errors, and iteratively fixes them via AI until successful execution.
- **Inline Code Completion (`inline_completion.py`)**: Cursor and GitHub Copilot-style ghost text completion engine. Context-aware (extracts imports, function signatures, and project context), features an LRU completion cache, and tracks acceptance rate telemetry.
- **Agentic Coder (`agentic_coder.py`)**: Devin and Claude Code-style autonomous task execution loop with plan-execute-test-fix cycle, shell tool integration, and automatic git commits.
- **Real-Time Collaboration (`realtime_collab.py`)**: Figma and CodeSandbox-style multi-user collaborative editing engine with Operational Transformation (OT) conflict resolution, user presence, active cursors, and revision history.
- **Workspace Intelligence (`workspace_intelligence.py`)**: Semantic codebase search, cross-file symbol indexing, architecture health scoring (0-100), dead code detection, circular dependency analysis, and auto-doc generation.
- **Voice-to-Code Interface (`voice_to_code.py`)**: Speech-to-code dictation, voice-driven editor actions (undo, save, run), design command interpreter, and AI voice query mode.
- **Live Preview Engine (`live_preview.py`)**: Multi-framework hot-reload preview (React, Next.js, Flutter, Flask, FastAPI, HTML) with file watching, error overlays, and AI-powered error fix suggestions.
- **Plugin Marketplace (`marketplace.py`)**: Built-in marketplace with one-click installation, dependency checking, auto-updates, and a curated catalog of 15+ plugins (AI, Themes, DevTools, Languages).
- **Smart Diff Viewer (`smart_diff.py`)**: Side-by-side and unified diff visualization with AI-generated explanations, security scanning (12 OWASP patterns), performance regression detection, and PR description auto-generation.
- **Security Hardening (`hardening.py`)**: Static Application Security Testing (SAST) with 12 built-in rules (SQL injection, command injection, path traversal, XSS, unsafe deserialization), secret/credential leak scanner, dependency vulnerability checker (pip-audit, npm audit), and HTML security report generator.
- **Interactive TUI Dashboard (`dashboard.py`)**: Beautiful terminal dashboard with project stats, git status, AI model health, keyboard shortcut cheatsheet, and command palette (Ctrl+P style) with fuzzy search.
- **Web Dashboard Server**: Local HTTP server serving a rich, responsive browser-based dashboard with real-time metrics and embedded AI Chat panel.
- **Enhanced CLI Commands**: Added `agent`, `complete`, `workspace`, `plugin`, `voice`, `query`, and `dashboard` to the `eostudio` CLI.
- **Comprehensive Unit Tests**: Added 53 new unit tests (`test_enhanced_features.py`) covering all new core modules with 100% pass rate.

### Changed
- Bumped version to `3.1.0` in `eostudio/__init__.py`.
- Upgraded the CLI entry point (`eostudio/cli/main.py`) to seamlessly register and expose all new commands.
- Enhanced the imports extraction pattern in `inline_completion.py` to extract precise module names for all supported languages.

---

## [3.0.1] - 2026-05-16

### Production Release — Unified EmbeddedOS-org v3.0.1

This is the synchronized production release across all 18 EmbeddedOS-org repos.

- Refreshed governance: LICENSE, NOTICE, CITATION.cff, SECURITY.md
- CI/CD pipelines hardened: release.yml, book-build.yml, video-build.yml, deploy-pages.yml
- Release artifacts produced for: Linux x64/arm64, macOS x64/arm64, Windows x64, Docker, plus per-repo embedded/mobile/extension targets
- mdBook documentation built and deployed to GitHub Pages
- Promo video rendered and attached as a release asset

## [3.0.0] - 2026-05-13

### Production Release — Unified EmbeddedOS-org v3.0.0

This is the synchronized production release across all 18 EmbeddedOS-org repos.

- Refreshed governance: LICENSE, NOTICE, CITATION.cff, SECURITY.md
- CI/CD pipelines hardened: release.yml, book-build.yml, video-build.yml, deploy-pages.yml
- Release artifacts produced for: Linux x64/arm64, macOS x64/arm64, Windows x64, Docker, plus per-repo embedded/mobile/extension targets
- mdBook documentation built and deployed to GitHub Pages
- Promo video rendered and attached as a release asset

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [2.0.0] - 2026-04-28

### Added
- **Automated Release Video Pipeline** (`core/video/release_video.py`)
  - `ChangelogParser` — parses git history between version tags using conventional commits
  - `ReleaseVideoGenerator` — generates Manim scenes with 6 slides (hero, features, fixes, stats, breaking changes, CTA)
  - TTS narration via edge-tts with configurable voice, rate, and pitch
  - ffmpeg video+audio combine with duration capping
  - JSON manifest with version, duration, resolution, and changelog summary
  - Example output: `EoStudio release-video --version 2.0.0 --output ./release-artifacts/video`

- **CI/CD Pipeline Builder** (`core/devtools/cicd.py`)
  - `PipelineBuilder` with `add_release_video_step()` for automated video in CI
  - `create_release_with_video_pipeline()` — 4-stage template (Test → Build → Video → Publish)
  - `to_github_actions_yaml()` — generate GitHub Actions workflow YAML

- **GitHub Actions Workflow** (`.github/workflows/release-video.yml`)
  - Triggers on `v*` tags and manual dispatch
  - Installs ffmpeg, Manim, edge-tts; generates video; uploads as release asset
  - Inputs: version override, skip narration toggle

- **`release-video` CLI Command**
  - `EoStudio release-video` — generate release video from git changelog
  - Options: `--version`, `--output`, `--voice`, `--no-narration`, `--from-tag`, `--to-tag`, `--product-name`, `--tagline`

- **Documentation** (`docs/release-video-guide.md`)
  - CLI usage with examples, Python API reference, CI/CD integration (GitHub Actions, GitLab CI)
  - SVG slide mockups showing each video slide
  - Configuration reference, TTS voice table, troubleshooting

- **72 Integration Tests**
  - Changelog parsing with mock git output
  - Manim script generation and Python syntax validation
  - Narration script segment structure
  - E2E pipeline with realistic argument-aware subprocess mocks
  - CLI smoke tests using Click CliRunner

## [1.0.0] - 2026-04-25 — Community Edition

### Added
- **Animation Engine** (`core/animation/`)
  - Keyframe system with 24 easing functions + cubic-bezier support
  - AnimationTimeline with clips, sequencing, and stagger
  - Spring physics simulator with 6 presets (gentle, wobbly, stiff, slow, molasses)
  - 25 animation presets: fadeIn, slideUp, scaleIn, bounce, shake, pulse, revealUp, etc.
  - Visual timeline widget with keyframe editing, transport controls, and zoom

- **Design System** (`core/ui_flow/`)
  - Design tokens: colors, typography, spacing, shadows with light/dark themes
  - Auto-layout engine (flexbox-like with constraints)
  - Component variants with state overrides (hover, active, focus, disabled)
  - Responsive breakpoints (mobile_sm, mobile, tablet, desktop, desktop_lg)
  - Export to CSS variables, Tailwind config, Style Dictionary JSON

- **AI UI Generation Pro** (`core/ai/generator_pro.py`)
  - text_to_animated_ui: Generate UI + animation data from text prompt
  - text_to_design_system: Generate complete design system from brand description
  - screenshot_to_ui: Convert screenshot to component structure (vision LLM)
  - accessibility_audit: WCAG 2.1 AA compliance check with fix suggestions
  - generate_palette: Full color palette from single brand color
  - suggest_layout: AI-powered layout optimization

- **Interactive Prototyping** (`core/prototyping/`)
  - 17 interaction triggers × 18 action types with condition support
  - 15 screen transition types with Framer Motion props generation
  - Gesture recognition (swipe, pinch, long-press, tap) with JS code gen
  - Finite state machine for prototype logic with variables and guards
  - Prototype player with 8 device frames and HTML export

- **Video & Promo Generation** (`core/video/`)
  - Screen recorder with frame capture and annotations
  - Layer-based video compositor with keyframe animation
  - MP4/GIF/WebM export via ffmpeg with 9 social media size presets
  - 6 promo templates: App Store, social square, product launch, Twitter, LinkedIn, Product Hunt

- **React Animation Codegen** (`codegen/react_motion.py`)
  - Full React app generation with Framer Motion animations
  - Full React app generation with GSAP animations
  - CSS @keyframes fallback generation
  - useAnimation, useScrollAnimation, useParallax hooks
  - AnimatePresence page transitions, stagger containers

- **Promo Editor** (`gui/editors/promo_editor.py`)
  - Visual promo video editor with template browser
  - Real-time preview with scrubber and layer management
  - Export to MP4/GIF/WebM with preset sizes

- **Design System Dialog** (`gui/dialogs/design_system_dialog.py`)
  - Visual design system manager with color, typography, variant tabs
  - One-click export to CSS, Tailwind, Style Dictionary, JSON

- **8 New CLI Commands**
  - `EoStudio react-motion` — Generate animated React app
  - `EoStudio generate-ui` — AI text-to-animated-UI
  - `EoStudio design-system` — AI design system generation
  - `EoStudio screenshot-to-ui` — Screenshot to UI components
  - `EoStudio promo` — Generate promotional content
  - `EoStudio prototype` — Export interactive HTML prototype
  - `EoStudio palette` — Generate color palette from brand color
  - Updated `codegen` with react-framer-motion, react-gsap targets

- **Upgraded UI Designer** — Complete rewrite with 6 tabs:
  - Design canvas with responsive device frames
  - Flow view with screen management
  - Prototype tab with device preview and interactions
  - AI Generate tab with 5 generation modes
  - Bottom animation timeline widget
  - Component/Tokens/Animate left panels, Properties/Export/Responsive right panels

- **Comprehensive Tests** — 200+ test cases across 11 test files
  - Unit tests: animation, design system, prototyping, video, react motion
  - Integration tests: end-to-end design-to-code workflows

### Changed
- Editor count: 12 → 13 (added Promo Editor)
- EditorManager registry updated with `promo` editor
- App menus expanded: Animation, Prototype, Design System, Video & Promo
- `codegen/__init__.py` expanded with react-motion dispatchers

## [0.1.0] - 2026-03-31

### Added
- Initial release of EoStudio
- Complete CI/CD pipeline with nightly, weekly, and QEMU sanity runs
- Full cross-platform support (Linux, Windows, macOS)
- ISO/IEC standards compliance documentation
- MIT license

[2.0.0]: https://github.com/embeddedos-org/EoStudio/releases/tag/v2.0.0
[1.0.0]: https://github.com/embeddedos-org/EoStudio/releases/tag/v1.0.0
[0.1.0]: https://github.com/embeddedos-org/EoStudio/releases/tag/v0.1.0
