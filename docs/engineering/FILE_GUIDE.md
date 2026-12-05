# Yuktara UI — Complete File Guide

This index covers every tracked repository file at the time it was generated. Descriptions explain the purpose of each file in plain language. Generated assets and binary fonts are identified as assets rather than source code. Always check imports and tests before moving a file.

## How to read this guide

- **Purpose** tells you why the file exists.
- **Generated** files should be changed through their source and generator, not by hand.
- **Tests** describe expected behavior; update them when behavior intentionally changes.
- A file can have a narrow purpose even when its implementation is large. Split it only when the new boundaries are clear and tests protect behavior.

## Package and public API

- `yuktara_ui/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/__main__.py` — Starts the command-line application by calling the CLI entry point.
- `yuktara_ui/_generated_design_tokens.py` — Contains Python constants generated from the canonical design-token file. Edit the token source and run the generator instead of editing this file by hand. **Generated file.**
- `yuktara_ui/cli.py` — Implements command-line entry points.
- `yuktara_ui/design_rules.py` — Defines the shared 4-point spacing grid, typography scale, golden-ratio layout helpers, touch targets and responsive design rules.
- `yuktara_ui/layout.py` — Re-exports layout classes from the native package so existing imports keep working.
- `yuktara_ui/native/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/accessibility.py` — Defines accessibility roles, labels and interaction semantics.
- `yuktara_ui/native/adaptive.py` — Chooses layouts that adapt to available window size.
- `yuktara_ui/native/animations.py` — Provides animation timing, spring motion and animated values.
- `yuktara_ui/native/application.py` — Starts and manages a Yuktara UI application.
- `yuktara_ui/native/colors.py` — Defines color values and color utilities.
- `yuktara_ui/native/colorspace.py` — Converts colors between color spaces.
- `yuktara_ui/native/compose/animations.py` — Provides animation timing, spring motion and animated values.
- `yuktara_ui/native/compose/composition_local.py` — Implements composition local in the declarative UI and state runtime.
- `yuktara_ui/native/compose/dispatchers.py` — Routes work to the correct UI/runtime execution context.
- `yuktara_ui/native/compose/dsl.py` — Implements dsl in the declarative UI and state runtime.
- `yuktara_ui/native/compose/modifier.py` — Builds reusable widget styling and behavior chains.
- `yuktara_ui/native/compose/runtime.py` — Coordinates composition, state updates and UI recomposition.
- `yuktara_ui/native/compose/state.py` — Stores observable state used to update the UI.
- `yuktara_ui/native/composition_local.py` — Re-exports Compose-style local values such as the current theme and layout rules.
- `yuktara_ui/native/core/accessibility.py` — Defines accessibility roles, labels and interaction semantics.
- `yuktara_ui/native/core/design_rules.py` — Implements shared design rules rules used across the library.
- `yuktara_ui/native/core/document.py` — Defines document layout and document-related data.
- `yuktara_ui/native/core/theme.py` — Defines semantic colors, typography and component theme values.
- `yuktara_ui/native/core/typography.py` — Defines font choices and text style rules.
- `yuktara_ui/native/dependencies/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/dependencies/manager.py` — Checks, downloads and installs the pinned Python and native dependencies needed by the runtime. It verifies downloads and stores native files in a per-user cache.
- `yuktara_ui/native/design_math.py` — Contains shared mathematical rules for visual geometry and spacing.
- `yuktara_ui/native/design_rules.py` — Re-exports the package-wide design math and layout rules for native-package imports.
- `yuktara_ui/native/design_tokens.json` — Canonical design-token source for colors, typography, spacing, radii and component dimensions. Generate the Python token constants from this file.
- `yuktara_ui/native/document.py` — Defines document layout and document-related data.
- `yuktara_ui/native/elevation.py` — Defines the shared shadow and elevation levels.
- `yuktara_ui/native/layout/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/layout/diagnostics.py` — Reports layout problems in a way developers can inspect.
- `yuktara_ui/native/layout/engine.py` — Measures widgets and calculates their final positions and sizes.
- `yuktara_ui/native/layout/geometry.py` — Defines points, rectangles, sizes, insets and layout constraints.
- `yuktara_ui/native/layout/node.py` — Defines the retained UI tree: each node stores its content, size, style and children.
- `yuktara_ui/native/layout/surface_geometry.py` — Calculates the geometry of a component's painted surface.
- `yuktara_ui/native/modifier.py` — Builds reusable widget styling and behavior chains.
- `yuktara_ui/native/overlays.py` — Coordinates UI elements drawn above normal content.
- `yuktara_ui/native/platform/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/platform/dispatcher.py` — Routes pointer and keyboard events to the correct UI element.
- `yuktara_ui/native/platform/events.py` — Defines normalized input event data shared across platforms.
- `yuktara_ui/native/platform/sdl3_events.py` — Connects sdl3 events to the operating system or input platform.
- `yuktara_ui/native/platform/sdl3.py` — Connects the UI runtime to SDL3 windows, input and display events.
- `yuktara_ui/native/platform/skia_bridge.py` — Connects native platform surfaces to Skia rendering.
- `yuktara_ui/native/preview.py` — Creates previews of UI components and screens.
- `yuktara_ui/native/reactivity/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/reactivity/component.py` — Defines reactive UI component behavior.
- `yuktara_ui/native/reactivity/reconcile.py` — Updates the retained UI tree when component output changes.
- `yuktara_ui/native/reactivity/scheduler.py` — Schedules state changes and UI work.
- `yuktara_ui/native/reactivity/state.py` — Stores observable state used to update the UI.
- `yuktara_ui/native/renderer.py` — Implements Skia drawing, surfaces, clipping and pixel output.
- `yuktara_ui/native/rendering/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/rendering/backend.py` — Defines the common drawing operations every renderer must support.
- `yuktara_ui/native/rendering/continuous_corner.py` — Builds the library's continuous and superellipse corner geometry.
- `yuktara_ui/native/rendering/renderer.py` — Implements Skia drawing, surfaces, clipping and pixel output.
- `yuktara_ui/native/rendering/tree_painter.py` — Walks the UI tree and asks the renderer to draw each visible part.
- `yuktara_ui/native/runtime.py` — Coordinates composition, state updates and UI recomposition.
- `yuktara_ui/native/text/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/text/linebreak.py` — Finds appropriate line-break positions in text.
- `yuktara_ui/native/text/measure.py` — Measures text and calculates line and paragraph sizes.
- `yuktara_ui/native/text/shaping.py` — Shapes text into glyph runs for rendering.
- `yuktara_ui/native/theme.py` — Defines semantic colors, typography and component theme values.
- `yuktara_ui/native/typography.py` — Defines font choices and text style rules.
- `yuktara_ui/native/widgets/__init__.py` — Defines what this package exposes to other parts of the library.
- `yuktara_ui/native/widgets/_base.py` — Shared helper functions used by widget classes.
- `yuktara_ui/native/widgets/_keycodes.py` — Maps keyboard key names to platform key codes.
- `yuktara_ui/native/widgets/_keys.py` — Shared keyboard key definitions.
- `yuktara_ui/native/widgets/_lucide.py` — Loads and prepares Lucide icon assets.
- `yuktara_ui/native/widgets/adaptive.py` — Chooses layouts that adapt to available window size.
- `yuktara_ui/native/widgets/advanced.py` — Implements the advanced UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/buttons.py` — Implements the buttons UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/containers.py` — Implements the containers UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/core.py` — Implements the core UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/data_display.py` — Implements the data display UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/data_views.py` — Implements the data views UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/display.py` — Implements the display UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/dropdown.py` — Implements the dropdown UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/extended.py` — Implements the extended UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/lazy.py` — Implements the lazy UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/navigation.py` — Implements the navigation UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/overlays.py` — Coordinates UI elements drawn above normal content.
- `yuktara_ui/native/widgets/panes.py` — Implements the panes UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/patterns.py` — Implements the patterns UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/pickers.py` — Implements the pickers UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/selection.py` — Implements the selection UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/surfaces.py` — Implements the surfaces UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/tabs.py` — Implements the tabs UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/native/widgets/text_input.py` — Implements the text input UI widgets. Keep public component behavior and styling consistent with the design system.
- `yuktara_ui/widgets.py` — Re-exports native widgets through the older top-level import path for compatibility.

## Tests

- `tests/native/test_accessibility_semantics.py` — Tests accessibility semantics behavior and protects it against regressions.
- `tests/native/test_adaptive_layout.py` — Tests adaptive layout behavior and protects it against regressions.
- `tests/native/test_adaptive_preview.py` — Tests adaptive preview behavior and protects it against regressions.
- `tests/native/test_adaptive_window.py` — Tests adaptive window behavior and protects it against regressions.
- `tests/native/test_adaptive_workspace.py` — Tests adaptive workspace behavior and protects it against regressions.
- `tests/native/test_advanced_components.py` — Tests advanced components behavior and protects it against regressions.
- `tests/native/test_advanced_layout.py` — Tests advanced layout behavior and protects it against regressions.
- `tests/native/test_animations.py` — Tests animations behavior and protects it against regressions.
- `tests/native/test_app_bar_alert.py` — Tests app bar alert behavior and protects it against regressions.
- `tests/native/test_benchmark_script.py` — Tests benchmark script behavior and protects it against regressions.
- `tests/native/test_blank_window.py` — Tests blank window behavior and protects it against regressions.
- `tests/native/test_cli.py` — Tests CLI behavior and protects it against regressions.
- `tests/native/test_colors.py` — Tests colors behavior and protects it against regressions.
- `tests/native/test_component_gallery_example.py` — Tests component gallery example behavior and protects it against regressions.
- `tests/native/test_compose_dispatchers.py` — Tests compose dispatchers behavior and protects it against regressions.
- `tests/native/test_compose_runtime.py` — Tests compose runtime behavior and protects it against regressions.
- `tests/native/test_composition_local_lazy.py` — Tests composition local lazy behavior and protects it against regressions.
- `tests/native/test_content_components.py` — Tests content components behavior and protects it against regressions.
- `tests/native/test_continuous_corner.py` — Tests continuous corner behavior and protects it against regressions.
- `tests/native/test_dependency_manager.py` — Tests dependency manager behavior and protects it against regressions.
- `tests/native/test_design_math_components.py` — Tests design math components behavior and protects it against regressions.
- `tests/native/test_design_math.py` — Tests design math behavior and protects it against regressions.
- `tests/native/test_design_system.py` — Tests design system behavior and protects it against regressions.
- `tests/native/test_design_tokens.py` — Tests design tokens behavior and protects it against regressions.
- `tests/native/test_desktop_application.py` — Tests desktop application behavior and protects it against regressions.
- `tests/native/test_document_layout.py` — Tests document layout behavior and protects it against regressions.
- `tests/native/test_elevation.py` — Tests elevation behavior and protects it against regressions.
- `tests/native/test_extended_widgets.py` — Tests extended widgets behavior and protects it against regressions.
- `tests/native/test_focus_board_example.py` — Tests focus board example behavior and protects it against regressions.
- `tests/native/test_geometry_validation.py` — Tests geometry validation behavior and protects it against regressions.
- `tests/native/test_icon_buttons.py` — Tests icon buttons behavior and protects it against regressions.
- `tests/native/test_image_component.py` — Tests image component behavior and protects it against regressions.
- `tests/native/test_ime_composition.py` — Tests IME composition behavior and protects it against regressions.
- `tests/native/test_input_components.py` — Tests input components behavior and protects it against regressions.
- `tests/native/test_layout_diagnostics.py` — Tests layout diagnostics behavior and protects it against regressions.
- `tests/native/test_layout_engine.py` — Tests layout engine behavior and protects it against regressions.
- `tests/native/test_layout_rules.py` — Tests layout rules behavior and protects it against regressions.
- `tests/native/test_list_detail_pane.py` — Tests list detail pane behavior and protects it against regressions.
- `tests/native/test_modifier.py` — Tests modifier behavior and protects it against regressions.
- `tests/native/test_navigation_scaffold.py` — Tests navigation scaffold behavior and protects it against regressions.
- `tests/native/test_nested_superellipse_geometry.py` — Tests nested superellipse geometry behavior and protects it against regressions.
- `tests/native/test_oklch_colorspace.py` — Tests OKLCH colorspace behavior and protects it against regressions.
- `tests/native/test_overlays.py` — Tests overlays behavior and protects it against regressions.
- `tests/native/test_palette_showcase.py` — Tests palette showcase behavior and protects it against regressions.
- `tests/native/test_paragraph_layout.py` — Tests paragraph layout behavior and protects it against regressions.
- `tests/native/test_patterns.py` — Tests patterns behavior and protects it against regressions.
- `tests/native/test_public_api.py` — Tests public API behavior and protects it against regressions.
- `tests/native/test_reactivity_runtime.py` — Tests reactivity runtime behavior and protects it against regressions.
- `tests/native/test_render_size_validation.py` — Tests render size validation behavior and protects it against regressions.
- `tests/native/test_renderer_models.py` — Tests renderer models behavior and protects it against regressions.
- `tests/native/test_rendering_dispatch.py` — Tests rendering dispatch behavior and protects it against regressions.
- `tests/native/test_resize_stress.py` — Tests resize stress behavior and protects it against regressions.
- `tests/native/test_responsive_layout.py` — Tests responsive layout behavior and protects it against regressions.
- `tests/native/test_retained_tree.py` — Tests retained tree behavior and protects it against regressions.
- `tests/native/test_runtime_benchmark_script.py` — Tests runtime benchmark script behavior and protects it against regressions.
- `tests/native/test_scroll_clipping.py` — Tests scroll clipping behavior and protects it against regressions.
- `tests/native/test_sdl3_events.py` — Tests SDL3 events behavior and protects it against regressions.
- `tests/native/test_sdl3_models.py` — Tests SDL3 models behavior and protects it against regressions.
- `tests/native/test_showcase_runtime.py` — Tests showcase runtime behavior and protects it against regressions.
- `tests/native/test_skia_visual_regression.py` — Tests Skia visual regression behavior and protects it against regressions.
- `tests/native/test_superellipse_geometry.py` — Tests superellipse geometry behavior and protects it against regressions.
- `tests/native/test_tabs_accessibility.py` — Tests tabs accessibility behavior and protects it against regressions.
- `tests/native/test_text_measurement.py` — Tests text measurement behavior and protects it against regressions.
- `tests/native/test_text_shaping.py` — Tests text shaping behavior and protects it against regressions.
- `tests/native/test_theme_colors.py` — Tests theme colors behavior and protects it against regressions.
- `tests/native/test_token_adoption.py` — Tests token adoption behavior and protects it against regressions.
- `tests/native/test_typography.py` — Tests typography behavior and protects it against regressions.
- `tests/native/test_ui_components.py` — Tests UI components behavior and protects it against regressions.
- `tests/native/test_window_metrics.py` — Tests window metrics behavior and protects it against regressions.
- `tests/test_modular_api.py` — Tests modular API behavior and protects it against regressions.

## Examples and tools

- `examples/component_gallery.py` — A runnable example demonstrating component gallery using the public Yuktara UI API.
- `examples/focus_board.py` — A runnable example demonstrating focus board using the public Yuktara UI API.
- `examples/palette_showcase.py` — A runnable example demonstrating palette showcase using the public Yuktara UI API.
- `scripts/benchmark_native_runtime.py` — A developer utility for benchmark native runtime.
- `scripts/benchmark_native.py` — A developer utility for benchmark native.
- `scripts/native_gpu_smoke.py` — A developer utility for native gpu smoke.
- `scripts/native_runtime_smoke.py` — A developer utility for native runtime smoke.
- `scripts/render_component_catalogue.py` — A developer utility for render component catalogue.
- `tools/generate_design_tokens.py` — Generates Python design-token code from the canonical token definitions.

## Documentation

- `ARCHITECTURE.md` — Describes the library architecture, runtime layers and the responsibilities of major modules.
- `CHANGELOG-NATIVE.md` — Records user-visible and developer-facing changes to the native UI runtime by release.
- `DEVELOPMENT_LOG.md` — Records implementation milestones, engineering decisions and ongoing development notes.
- `docs/component-catalogue-reference.md` — Explains component catalogue reference for developers. Read this before changing the related feature.
- `docs/design-tokens-and-theming.md` — Explains design tokens and theming for developers. Read this before changing the related feature.
- `docs/LAUNCH.md` — Explains LAUNCH for developers. Read this before changing the related feature.
- `docs/native-accessibility.md` — Explains native accessibility for developers. Read this before changing the related feature.
- `docs/native-advanced-layout.md` — Explains native advanced layout for developers. Read this before changing the related feature.
- `docs/native-animation-accessibility.md` — Explains native animation accessibility for developers. Read this before changing the related feature.
- `docs/native-architecture-audit.md` — Explains native architecture audit for developers. Read this before changing the related feature.
- `docs/native-card-radio-ux.md` — Explains native card radio ux for developers. Read this before changing the related feature.
- `docs/native-component-library.md` — Explains native component library for developers. Read this before changing the related feature.
- `docs/native-dependency-management.md` — Explains native dependency management for developers. Read this before changing the related feature.
- `docs/native-document-layout.md` — Explains native document layout for developers. Read this before changing the related feature.
- `docs/native-input-components.md` — Explains native input components for developers. Read this before changing the related feature.
- `docs/native-input-events.md` — Explains native input events for developers. Read this before changing the related feature.
- `docs/native-layout-engine.md` — Explains native layout engine for developers. Read this before changing the related feature.
- `docs/native-overlay-components.md` — Explains native overlay components for developers. Read this before changing the related feature.
- `docs/native-palette-showcase.md` — Explains native palette showcase for developers. Read this before changing the related feature.
- `docs/native-performance-benchmarking.md` — Explains native performance benchmarking for developers. Read this before changing the related feature.
- `docs/native-platform-parity-roadmap.md` — Explains native platform parity roadmap for developers. Read this before changing the related feature.
- `docs/native-reactivity-runtime.md` — Explains native reactivity runtime for developers. Read this before changing the related feature.
- `docs/native-renderer.md` — Explains native renderer for developers. Read this before changing the related feature.
- `docs/native-rendering-input.md` — Explains native rendering input for developers. Read this before changing the related feature.
- `docs/native-responsive-layout.md` — Explains native responsive layout for developers. Read this before changing the related feature.
- `docs/native-retained-tree.md` — Explains native retained tree for developers. Read this before changing the related feature.
- `docs/native-runtime-stabilization.md` — Explains native runtime stabilization for developers. Read this before changing the related feature.
- `docs/native-scrolling-and-clipping.md` — Explains native scrolling and clipping for developers. Read this before changing the related feature.
- `docs/native-technology-stack.md` — Explains native technology stack for developers. Read this before changing the related feature.
- `docs/native-text-editor.md` — Explains native text editor for developers. Read this before changing the related feature.
- `docs/native-text-layout.md` — Explains native text layout for developers. Read this before changing the related feature.
- `docs/native-text-paragraphs.md` — Explains native text paragraphs for developers. Read this before changing the related feature.
- `docs/native-text-shaping.md` — Explains native text shaping for developers. Read this before changing the related feature.
- `docs/oklch-and-nested-superellipse.md` — Explains oklch and nested superellipse for developers. Read this before changing the related feature.
- `docs/README.md` — Explains README for developers. Read this before changing the related feature.
- `docs/RELEASE-NOTES-DRAFT.md` — Explains RELEASE NOTES DRAFT for developers. Read this before changing the related feature.
- `docs/releases/native-2.3.md` — Explains native 2.3 for developers. Read this before changing the related feature.
- `docs/releases/native-2.4.md` — Explains native 2.4 for developers. Read this before changing the related feature.
- `docs/releases/native-2.5.md` — Explains native 2.5 for developers. Read this before changing the related feature.
- `docs/releases/native-2.6.md` — Explains native 2.6 for developers. Read this before changing the related feature.
- `docs/releases/native-2.7.md` — Explains native 2.7 for developers. Read this before changing the related feature.
- `docs/releases/native-2.8.md` — Explains native 2.8 for developers. Read this before changing the related feature.
- `docs/releases/native-2.9.md` — Explains native 2.9 for developers. Read this before changing the related feature.
- `docs/releases/native-3.0.md` — Explains native 3.0 for developers. Read this before changing the related feature.
- `docs/releases/native-3.1.md` — Explains native 3.1 for developers. Read this before changing the related feature.
- `docs/releases/native-3.2.md` — Explains native 3.2 for developers. Read this before changing the related feature.
- `docs/releases/native-3.3.md` — Explains native 3.3 for developers. Read this before changing the related feature.
- `docs/sdl3-window-host.md` — Explains sdl3 window host for developers. Read this before changing the related feature.
- `docs/ui-consistency-audit.md` — Explains ui consistency audit for developers. Read this before changing the related feature.
- `docs/ui-library-design-guidelines.md` — Explains ui library design guidelines for developers. Read this before changing the related feature.
- `docs/yuktara-clarity-design-language.md` — Explains yuktara clarity design language for developers. Read this before changing the related feature.
- `docs/yuktara-clarity-visual-system.md` — Explains yuktara clarity visual system for developers. Read this before changing the related feature.
- `docs/yuktara-design-math.md` — Explains yuktara design math for developers. Read this before changing the related feature.
- `README.md` — Introduces Yuktara UI, explains installation and usage, and links to project documentation.
- `yuktara_ui/native/assets/fonts/README.md` — Lists the bundled font families and explains how the text renderer uses them.

## Project configuration and automation

- `.github/workflows/ci.yml` — Runs the automated continuous-integration checks for pushes and pull requests.
- `.github/workflows/native-integration.yml` — Runs integration checks for the native runtime and its platform dependencies.
- `.github/workflows/release.yml` — Builds and publishes packaged release artifacts when a release is created.
- `.github/workflows/skia-visual.yml` — Runs visual-rendering checks for the Skia backend.
- `.gitignore` — Lists generated files, local environments and temporary files that Git should not track.
- `.idea/.gitignore` — Excludes local IDE files that should not be committed.
- `.idea/inspectionProfiles/profiles_settings.xml` — Stores IDE code-inspection profile settings for the project.
- `.idea/misc.xml` — Stores project-level IDE settings such as Python SDK and language configuration.
- `.idea/modules.xml` — Lists the modules configured in the IDE project.
- `.idea/vcs.xml` — Stores the IDE's version-control integration settings.
- `.idea/yuktara-ui.iml` — IDE module metadata for opening Yuktara UI as a project.
- `pyproject.toml` — Defines Python package metadata, build settings, dependencies and developer-tool configuration.
- `requirements-dev.txt` — Lists additional packages used for development, testing and code quality checks.
- `Yuktara-UI-3.3.0-dev0-SHA256SUMS.txt` — Contains SHA-256 checksums used to verify the integrity of the 3.3.0 development release files.

## Asset files

The repository also includes font files and Lucide SVG icons under `yuktara_ui/native/assets/`. These are runtime resources, not Python source files. Preserve their licenses and notices when updating them. Font files should be updated as a complete, licensed font family; icon files should retain their upstream attribution.

## Important maintenance rule

This file guide is an index, not permission to move files. The public API, imports, packaging configuration, runtime loading paths and tests must be updated together when a file is moved.

## Runtime assets — complete inventory

- `yuktara_ui/native/assets/fonts/OFL.txt` — Font license. Keep this with the font files.
- `yuktara_ui/native/assets/fonts/README.md` — Explains the bundled asset family and its use.
- `yuktara_ui/native/assets/fonts/YuktaraUISans-Bold.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISans-BoldItalic.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISans-Italic.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISans-Light.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISans-Medium.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISans-Regular.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISans-SemiBold.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISansDisplay-Bold.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISansDisplay-Medium.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISansDisplay-Regular.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/fonts/YuktaraUISansDisplay-SemiBold.otf` — Bundled OpenType font file used by the text renderer.
- `yuktara_ui/native/assets/icons/lucide/activity.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/arrow-left.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/bell.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/calendar-days.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/check.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/chevron-down.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/chevron-left.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/chevron-right.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/chevron-up.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/circle-check.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/circle-x.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/circle.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/ellipsis.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/file-text.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/folder.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/house.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/info.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/layout-grid.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/LICENSE` — Upstream icon license. Keep this with the icon assets.
- `yuktara_ui/native/assets/icons/lucide/menu.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/minus.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/NOTICE` — Upstream attribution notice for the icon assets.
- `yuktara_ui/native/assets/icons/lucide/plus.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/refresh-cw.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/save.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/search.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/settings.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/trash.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/triangle-alert.svg` — Bundled Lucide vector icon available to the icon loader.
- `yuktara_ui/native/assets/icons/lucide/x.svg` — Bundled Lucide vector icon available to the icon loader.

## Coverage

This inventory was generated from the GitHub repository tree on 5 December 2026. It includes source, tests, docs, examples, project configuration, workflows and runtime assets. Re-run the inventory when files are added or removed.
