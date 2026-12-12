# Yuktara UI

Yuktara UI is a Python-first native desktop UI framework by Yuktara Technologies.
Applications are composed from Python components and retained layout nodes. The
framework measures and arranges the interface, Skia paints CPU-raster frames
by default, and SDL3 provides the desktop window and input/event host. An
experimental opt-in SDL3/OpenGL + Skia GPU renderer is available.

> **Development status:** experimental native desktop framework, version
> `3.3.0.dev0`.

## Architecture

All library Python packages live directly under `src/`, grouped by
responsibility. Components, rendering, themes, and platform integrations each
have their own Python package.

```text
src/
  assets/          bundled fonts and icons
  component/       public controls and component implementations
  compose/         declarative UI runtime and composition state
  core/            shared UI models and design rules
  dependencies/    optional native dependency setup
  integrations/    SDL3 windowing, events, and platform adapters
  layout/          retained nodes, geometry, and layout algorithms
  reactivity/      component state and reconciliation
  rendering/       renderer backends and tree painting
  text/            text measurement, shaping, and line breaking
  themes/          semantic theme and color APIs
```

Import APIs directly from their owning packages, such as `component`,
`layout`, `compose`, and `rendering`. There are no compatibility facade
packages.

The runtime pipeline is:

1. Build a retained `LayoutNode` tree from application components.
2. Measure and arrange nodes with the backend-neutral layout engine.
3. Paint the retained tree with the Skia CPU raster renderer.
4. Present rendered frames through the SDL3 window host.
5. Normalize SDL3 input events and dispatch them to the active UI tree.

Layout, state, reconciliation and input dispatch remain backend-neutral. SDL3
and Skia-specific operations are isolated in their respective adapters. This
repository does not contain an HTML/CSS/JavaScript renderer, browser runtime,
WebView or pywebview implementation.

## Quick start

Create a virtual environment and install the development package:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
```

Provision native dependencies:

```bash
yuktara-ui setup
```

Open the typography lab to inspect semantic text roles, wrapping, rich text,
and text-field behavior with logical-pixel rulers:

```bash
python examples/text_ruler_gallery.py
```

Open the button lab to inspect variants, sizes, states, icon buttons, and
floating action buttons:

```bash
python examples/button_ruler_gallery.py
```

`Button` is the shared text-button component. Set `style` to `filled`, `tinted`,
`outlined`, `plain`, or `destructive` to change its appearance; `variant` remains
available for compatibility with existing code.

Themed components share `Component` configuration: `theme`, `key`, and a
chainable Compose-style `modifier`. These shared options are keyword-only and
apply consistently across component families:

```python
from component import Button
from compose.modifier import Modifier

Button(
    "Continue",
    modifier=Modifier().fill_max_width().padding(horizontal=16),
)
```

Component-specific constructor options remain focused on content and behavior;
layout, spacing, semantics, and visual adjustments belong in `Modifier`.

Buttons use 36/44/52 logical-pixel visual heights for small, medium, and large
sizes. Their hit targets follow `NativeTheme.minimum_touch_target` (48 by
default); set `minimum_touch_target=44` on `Button` or `IconButton` for Apple
platform sizing without changing other controls. Buttons also accept semantic
color overrides, rounded/capsule shapes, custom content padding, and width
constraints.

For the runtime stack and baseline developer tools, install:

```bash
python -m pip install -e ".[full]"
```

These packages remain optional adapters; installing them does not switch the
current SDL3 ctypes host, CPU Skia renderer, or internal layout engine. The GPU
backend must be selected explicitly with `renderer_backend="opengl"`. See the
[native technology stack map](docs/native-technology-stack.md) for what is
implemented and what still needs an integration spike.

Yuktara UI handles the native window, renderer, theme, and default monitor-based
window size. A minimal text app uses the component and application packages:

```python
from component import Label, column
from compose.application import run_app

def app():
    return column(Label("Hello, World!", role="title"))

run_app(app)
# Opt in to SDL3/OpenGL + Skia GPU rendering:
# run_app(app, renderer_backend="opengl")
```

For Jetpack Compose-style code, use the object-oriented Compose DSL:

```python
from compose.application import run_app
from compose.dsl import Composable, UI


class Counter(Composable):
    def render(self):
        count = self.state(0)
        return UI.Column(
            UI.Text(f"Count: {count.value}", role="headline"),
            UI.Button(
                "Increment",
                on_click=lambda _event: count.update(lambda value: value + 1),
            ),
        )


run_app(Counter().build)
```

Run the interactive native component gallery to explore the library's
controls, layouts, data views, navigation, product patterns, and surfaces:

```bash
python -m examples.component_gallery
```

For a working desktop application built from the same controls, run Yuktara
Flow, a local-first project planner with task search, due dates, notes, project
progress, and a Material-inspired navigation layout:

```bash
python -m examples.yuktara_flow
```

Yuktara Flow stores its data in `~/.yuktara/deskflow.json`.

## Development checks

```bash
python -m pytest -q tests/native
python -m compileall -q src examples scripts
python -m build --wheel
```

The CI workflow runs the native test suite and package build across its
configured operating-system and Python-version matrix. The separate native
integration workflow provisions SDL3 and Skia and exercises CPU and OpenGL
rendering under a virtual X11 display.

## Documentation

Browse the [documentation index](docs/README.md) for project architecture,
development records, feature guides, platform notes and release history.
See the [native technology stack map](docs/native-technology-stack.md) for the
recommended libraries and their integration status.

## Runtime dependencies and limitations

- SDL3 3.4.20 provides the desktop window and event host.
- Skia Python 144.1 provides CPU raster rendering, text metrics, and the
  experimental OpenGL surface backend.
- HarfBuzz shaping is optional and requires the `shaping` extra plus explicit
  font-file configuration.
- Native dependencies are provisioned into a per-user cache; the first setup
  requires an internet connection.
- Set `YUKTARA_UI_NO_AUTO_INSTALL=1` to disable automatic dependency
  installation and downloads.
- Set `YUKTARA_UI_CACHE_DIR` to override the native dependency cache.
- Set `YUKTARA_UI_SDL3_LIBRARY` to use an explicit SDL3 library path.

CPU raster remains the default and fallback. The OpenGL backend currently
targets SDL's default framebuffer and has only been exercised on the
development machine and in the Linux/Xvfb integration workflow. Automated
tests do not certify physical-device behavior, mixed-DPI multi-monitor
handling, IME, clipboard or native accessibility integration on every
supported operating system. Validate those capabilities on each target
platform before release. Mobile backends are not included.

## License

No open-source license has been selected. The source distribution remains
proprietary until Yuktara Technologies adds an explicit license.
