# Yuktara UI

Yuktara UI is a Python-first UI framework by Yuktara Technologies.
Applications are composed from Python components and retained layout nodes. The
framework measures and arranges the interface, Skia paints CPU-raster frames
by default, and SDL3 provides the desktop window and input/event host. An
experimental opt-in SDL3/OpenGL + Skia GPU renderer is available.

> **First internal build · 0.1.0**  
> Desktop, browser and native mobile targets are experimental.

## Architecture

All library Python packages live directly under `src/`, grouped by
responsibility. Components, rendering, themes, and platform integrations each
have their own Python package.

```text
src/
  assets/          bundled fonts and icons
  yuktara/ui/      app-facing widgets, Material 3, lifecycle, and window APIs
  component/       curated compatibility exports
  compose/         composition state, Activity/ViewModel lifecycle, and runtime
  core/            shared UI models and design rules
  dependencies/    optional native dependency setup
  integrations/    SDL3 windowing, events, and platform adapters
  layout/          retained nodes, geometry, and layout algorithms
  reactivity/      component state and reconciliation
  rendering/       renderer backends and tree painting
  text/            text measurement, shaping, and line breaking
  themes/          semantic theme and color APIs
```

Import app widgets from `yuktara.ui` and `yuktara.ui.material3`, lifecycle
helpers from `yuktara.ui.lifecycle`, and window APIs from `yuktara.ui.window`.
Lower-level layout and rendering packages are framework implementation details.

See the [public API map](docs/guides/api-reference.md) for canonical imports
and the [component guide](docs/guides/components.md) for specialized controls
versus catalog shells.

### Public API ownership

The canonical app surface is `yuktara.ui`; `yuktara.ui.material3` contains the
Material 3 widget catalog. Stateful screens use `yuktara.ui.lifecycle`, and
windows use `yuktara.ui.window.AppWindow` with `set_content`.

`yuktara.NativeTheme` and `compose.composition_local.LocalTheme` are the
theme APIs. Generated `CatalogComponent` names are catalog shells unless
the component guide marks a specialized implementation. All framework APIs
remain experimental at version `0.1.0`.

The runtime pipeline is:

1. Build a retained `LayoutNode` tree from application components.
2. Measure and arrange nodes with the backend-neutral layout engine.
3. Paint the retained tree with the Skia CPU raster renderer.
4. Present rendered frames through the SDL3 window host.
5. Normalize SDL3 input events and dispatch them to the active UI tree.

Layout, state, reconciliation and input dispatch remain backend-neutral.
The web target runs the Python entry point in Pyodide WebAssembly and paints
the same layout tree with CanvasKit on WebGL. Python handles browser events,
text editing and animation frames. The host requests frames when the view
changes or an animation is running. The build copies both WebAssembly runtimes
into the output directory so the app can run without a CDN.

## Unit literals in Python

Use one .py file for your screen. The following Compose-style layout works
with Python, standard imports and the Yuktara launcher.

    from yuktara.ui import Arrangement, Column, Modifier, Text

    Column(
        Text("Project", size="16sp", line_height="24sp"),
        verticalArrangement=Arrangement.spacedBy("8dp"),
        modifier=Modifier().padding("24dp"),
    )

Run the counter with Python or with the Yuktara launcher on Windows.

    python examples/clean_compose_app.py
    yuktara-ui run windows examples/clean_compose_app.py

For an entry file launched or bundled by Yuktara, you can omit the quotes.

    Column(
        Text("Project", size=16sp),
        verticalArrangement=Arrangement.spacedBy(8dp),
        modifier=Modifier().padding(24dp),
    )

The launcher translates unquoted suffixes in the entry file before Python
parses it. Direct Python execution, imported modules and standard IDE parsers
require the quoted form. Use dp for layout and sp for typography. Bare
numeric sizes and mismatched units are rejected.

## Shared control shapes

Buttons and dropdowns use the theme's full radius by default. The same immutable
presets are available from both `yuktara.ui` and `yuktara.theme`.

```python
from yuktara.theme import dp
from yuktara.ui import Button, Dropdown, Modifier, Shape, Shapes

Button(on_click=save, text="Save", shape=Shapes.pill)
Dropdown(options=("Design", "Product"), shape=Shapes.large, item_shape=Shapes.medium)
panel = Modifier().background(0xFF445588, radius=Shape.corners(dp(16), dp(16), dp(4), dp(4)))
```

Choose `rectangle`, `extra_small`, `small`, `medium`, `large`, `extra_large`,
`pill`, or `circle` (use equal width and height). Use `top`, `bottom`, `left`
and `right` for grouped controls. Custom corners start at the top left and
proceed clockwise. Text fields, cards and surfaces also accept `shape=`.
Where a dp-based `radius=` is supported, supply only one of the two arguments.

### Compose-style shapes

Preview the presets in [light mode](docs/yuktara-shapes-light.png) or [dark mode](docs/yuktara-shapes-dark.png).

Use `RectangleShape`, `CircleShape`, `PillShape` and `OvalShape` directly.
A circle on a wide control becomes a pill. An oval stretches across the bounds.
Use factories for configurable shapes.

    from yuktara.theme import dp
    from yuktara.ui import (
        Button, CutCornerShape, GenericShape, PolygonShape, RoundedCornerShape,
        Shapes, SquircleShape, StarShape,
    )

    Button(save, "Save", shape=SquircleShape())
    Button(cancel, "Cancel", shape=CutCornerShape(dp(10)))
    corners = RoundedCornerShape(dp(20), dp(4), dp(20), dp(4), rtl=True)
    badge = PolygonShape(6, rotation=0)
    sparkle = StarShape(8, inner_radius=0.65)
    wedge = GenericShape([(0, 0), (1, 0.5), (0, 1)])

Rounded and cut factories take one size or four clockwise sizes starting at
top-start. Pass rtl=True to mirror start and end. AbsoluteRoundedCornerShape
and AbsoluteCutCornerShape always start at top-left. Sizes require dp.
GenericShape takes a closed polygon in the unit square. SquircleShape defaults
to exponent 4. Use 2 for an ellipse or higher values up to 32 for flatter sides.

Shapes also includes oval, squircle, cut, diamond, triangle, pentagon, hexagon,
octagon, star, leaf, arch and ticket. For narrow silhouettes use icon-sized
content with generous padding. Rebuild the native renderer when upgrading
from a version without polygon support.

## Component gallery

After installing this project with `python -m pip install -e .`, use the
desktop command matching your operating system.

```bash
yuktara-ui run windows examples/component_gallery.py
yuktara-ui run macos examples/component_gallery.py
yuktara-ui run linux examples/component_gallery.py
```

For Chrome, install the web tools once with Node.js and npm, then start the
local server. On Windows PowerShell you can use `npm.cmd`.

```bash
npm install --prefix build/web-tools --ignore-scripts pyodide@0.29.3 canvaskit-wasm@0.40.0 playwright-core@1.57.0
yuktara-ui run web examples/component_gallery.py --output build/gallery --port 8765
```

Open [Component Studio](http://127.0.0.1:8765/). Stop a foreground server
with Ctrl+C. Run the command again after changing Python sources.

Choose **Browse components**, pin a component, and select **Review**. Enter
your name and a verdict. **Needs work** requires a note. Save to update the
dashboard, review queue, family totals, and activity log. Each component has
one editable review. Unsaved drafts last only until the app closes.

Desktop saves to `~/.yuktara/studio/reviews.json`. Chrome uses local storage
for the current browser profile and origin. These workspaces are separate.
**Export JSON** opens a native Save As dialog on desktop or downloads a snapshot
in the browser. Snapshots include reviewer names, notes, pins, and up to
100 recent actions.

Studio merges independent changes from other desktop windows or tabs on
the next save. When another session has changed the same review, choose
**Load saved version** to discard your edits or **Keep my draft** to retain
them. Saving again after keeping the draft replaces the stored version.
Browser writes use Web Locks on HTTPS or localhost. A storage failure leaves
the draft open. Check the status bar before closing the tab.

**Next pending** follows the review queue's filters and sort order, skips the
current component, and wraps once. Clear the filters to resume the full queue.

### Native mobile preview

The mobile build command runs your trusted Python entry on the build machine.
It compiles one screen into a view description that Android Views or SwiftUI
loads on the device. No WebView, browser bundle, Node.js or Python interpreter
is required on the phone. Rebuild after changing the Python source.

Use [the portable example](examples/portable.py) to try a counter, editable
fields, a live greeting, a switch and a checkbox.

```powershell
python -m dependencies.cli build android examples/portable.py --output build/device-test
python -m dependencies.cli build ios examples/portable.py --output build/device-test
```

**Android** requires a JDK with `javac` and `keytool`, Android SDK platform
and build tools. Set `ANDROID_HOME` to the SDK root and put platform-tools
on PATH. The output is a locally signed debug APK for API 26 or later.
Keep the generated debug key private and reuse the output directory for updates.

```powershell
adb devices
adb -s SERIAL install build/device-test/android/yuktara-debug.apk
adb -s SERIAL shell am start -n com.yuktara.nativepreview/.MainActivity
python scripts/smoke_android.py --serial SERIAL
```

Replace `SERIAL` with the authorized device ID. The optional test interacts
with the foreground example, toggles controls and enters Ada in the empty
name field. It requires USB debugging, an unlocked screen, and permission
to inject test input. The preview package ID is shared across examples.

**iOS** generates `build/device-test/ios/Yuktara.xcodeproj` with the SwiftUI
source and screen resource alongside it. Open the project on a Mac with
Xcode, choose an iOS 16+ simulator, and run. A physical device also needs a
signing team and a unique bundle identifier. Regeneration replaces the generated files.

**Supported Python subset** includes `LayoutNode.column`, `LayoutNode.row`,
`Text`, `Button`, `TextField`, `NumberField`, `EmailField`, `TextArea`,
`SecureField`, `Switch` and `Checkbox`. Native controls own appearance,
input, focus and accessibility. Yuktara custom painting, modifiers,
arbitrary Python callbacks, dynamic composition and the full Component Studio
are outside this preview. Use `compose.mobile.Increment(text_node, amount)`
for button actions or `BindText(text_node, prefix)` for changes.
Screen values are packaged with the app. Keep secrets out of the source.

### Native title bars

Use **Buttons & Actions → Window appearance** in Component Studio to change
the window material. These effects apply to the system frame. Yuktara
continues to draw the application content.

```python
from compose.application import DesktopApp, TitleBar

app = DesktopApp(title="Workspace", title_bar_mode=TitleBar.NATIVE)
```

| Preset | Windows | macOS |
| --- | --- | --- |
| `TitleBar.AUTO` (default) | System frame | System frame |
| `TitleBar.NATIVE` | Mica | Liquid Glass |
| `TitleBar.FROSTED` | Acrylic | Vibrancy |
| `TitleBar.TRANSPARENT` | Transparent caption request | Transparent title bar |

The same presets work with `run_app(screen, title_bar_mode=TitleBar.NATIVE)`
and `app.window.configure_native_title_bar(mode=TitleBar.FROSTED)`.
Use `TitleBar.options()` to populate a picker for the current OS. The gallery
highlights the requested mode, shows the accepted effect, and lets you copy
the Python window setup with **Copy code**.

To choose each desktop material independently, use the same setup on both systems.

```python
app = DesktopApp(title_bar_mode=TitleBar.for_platform(
    windows=TitleBar.MICA_ALT,
    macos=TitleBar.VIBRANCY,
))
```

Both choices are validated on every platform. Other platforms use `AUTO`.
Under **Buttons & Actions**, pick both settings in the gallery, even in Chrome.
Only the current desktop OS can preview its native material. **Save appearance**
keeps both choices and the current light or dark theme in the local workspace.
**Revert** restores the saved appearance. **Reset defaults** previews light mode
and the Native presets. Save to keep that reset after restarting.

On Windows, choose `auto`, `mica`, `mica_alt`, `acrylic`, `transparent`, or
`none`. Windows controls the final appearance and may suppress transparency.
On macOS, install the Cocoa bridge with `python -m pip install ".[macos]"`
from the checkout. The `app` extra includes it on macOS.
`liquid_glass` places the title in an AppKit glass accessory on macOS 26+
and falls back to `vibrancy` when the glass class is unavailable. Reduce
Transparency, missing Cocoa bindings, and unsupported platforms use the
standard frame. Use `transparent` for a transparent macOS title bar.

After launch, call `app.window.configure_native_title_bar(mode="auto")` on
the desktop UI thread to restore the system frame. The method returns the
accepted mode, also available as `app.window.applied_title_bar_mode`.
Borderless windows and web apps have no native title-bar controls.

### Native browser styling

Choose **Buttons & Actions → Window appearance → Web** to preview Full, Card,
or Glass in Chrome. Save the selection alongside your desktop preferences.
Use **Copy code** to generate the matching Python setup.

```python
from compose.application import DesktopApp, WebFrame, WebStyle

app = DesktopApp(
    title="Design workspace",
    web_style=WebStyle(
        frame=WebFrame.GLASS,
        scheme="system",
        toolbar=True,
        css="""
            :root { --accent: #7355ed; --radius: 18px; --max-width: 1280px; }
            #web-toolbar { letter-spacing: .02em; }
            @media (max-width: 800px) { #web-title { font-size: 13px; } }
        """,
    ),
)
```

`run_app` accepts the same `web_style`. Full is the default edge-to-edge
canvas. Card adds a responsive frame. Glass adds gradients and backdrop
blur with an opaque fallback. The optional HTML toolbar includes a native
fullscreen button. `scheme` accepts `system`, `light`, or `dark`.

CSS applies to the host page, including `#web-frame`, `#web-toolbar`,
`#web-title`, `#web-fullscreen`, and the `#surface` canvas. Widgets drawn
inside that canvas use `NativeTheme` and component properties. Only pass
trusted application stylesheets. Desktop apps ignore browser styling.

At runtime, use `app.services.supports_css("backdrop-filter", "blur(8px)")`
or `app.services.matches_media("(prefers-reduced-motion: reduce)")` to
query the browser. `app.services.set_web_style(WebStyle())` replaces the
current stylesheet and restores the default frame.

### Desktop and web services

Open **Buttons & Actions** in the gallery to copy the selected component's
Python import, toggle fullscreen, or apply the current system theme once.
Use these APIs from a click handler after `DesktopApp.run` opens the window.

```python
def copy_import(event):
    app.services.copy_text("from yuktara.ui import Button", finished)

def finished(error):
    print(error or "Copied")
```

The same completion callback works with `app.services.toggle_fullscreen(done)`
and `app.services.save_text("notes.txt", text, done)`. It receives `None` on
success or a message on cancellation or failure. Browser download success
means the request was issued. Clipboard access can be denied by the browser.
`app.services.system_theme` returns `"light"`, `"dark"`, or `None` when unknown.

For static hosting, use `yuktara-ui build web examples/component_gallery.py --output build/gallery`.
Serve the contents of `build/gallery/web` over HTTP or HTTPS, including
`.wasm` files with MIME type `application/wasm`. The included server binds
only to loopback. The generated bundle contains the Python entry source,
framework code and bundled assets. Keep credentials and private logic out
of client code. Sibling application modules and third-party Python packages
are not automatically bundled.

Use `run_app`, `DesktopApp.run` or `Activity.run` in the entry file. See
[the portable example](examples/portable.py). The browser host supports a
single window. Native APIs, background Python threads, Skia-specific effects
and a browser screen-reader bridge are outside this initial implementation.
Browser smoke tests use installed Chrome and the tools above.

```bash
node scripts/smoke_web.cjs build/gallery/web --gallery
```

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

Public widgets are composable functions. Button takes a zero-argument
action and a text label or content slot. Choose OutlinedButton, TextButton,
FilledTonalButton or ElevatedButton for a different visual treatment.

```python
from yuktara.theme import dp
from yuktara.ui import Button, Icon, Modifier, Text

button = Button(
    lambda: print("Saved"),
    content=lambda: (Icon("check"), Text("Save")),
    modifier=Modifier().fillMaxWidth().padding(horizontal=dp(16)),
)
```

See the [combined upgrade plan](docs/architecture/UI_UPGRADE_PLAN.md)
for the breaking changes and the [public inventory](docs/architecture/DECLARATIVE_WIDGET_INVENTORY.md)
for the complete catalog.

For the runtime stack and baseline developer tools, install:

```bash
python -m pip install -e ".[full]"
```

These packages remain optional adapters; installing them does not switch the
current SDL3 ctypes host, CPU Skia renderer, or internal layout engine. The GPU
backend must be selected explicitly with `renderer_backend="opengl"`. See the
[current architecture findings](docs/architecture-audit.md) for the documented
framework gaps and incremental implementation backlog.

Yuktara UI handles the native window, renderer, theme, and default monitor-based
window size. A minimal text app uses the public UI and window packages:

```python
from yuktara.ui import Text
from yuktara.ui.window import AppWindow, set_content

def app():
    return Text("Hello, World!", role="title")

window = AppWindow(title="Hello, World!")
set_content(window, app)
window.run()
# Opt in to SDL3/OpenGL + Skia GPU rendering:
# window.renderer_backend = "opengl"
```

For stateful screens, use the function composition API:

```python
from yuktara.ui import Button, Column, Text
from yuktara import sp
from yuktara.ui.lifecycle import remember_state
from yuktara.ui.window import AppWindow, set_content
from compose.state import composable


@composable
def Counter():
    count = remember_state(0)
    return Column(
        content=(
            Text(f"Count: {count.value}", role="headline"),
            Button(lambda: count.update(lambda n: n + 1), "Increment"),
        ),
    )


window = AppWindow(title="Counter")
set_content(window, Counter)
window.run()
```

The UI namespace exposes the same functions as yuktara.ui.

For class-based screen ownership with an activity-scoped `ViewModel`, see
[`examples/counter_activity.py`](examples/counter_activity.py). `Activity`
maps lifecycle callbacks to the native window and clears its model store when
the activity exits.

For route navigation with entry-scoped `ViewModel` and saved state, see
[`examples/navigation_app.py`](examples/navigation_app.py).

Run the interactive native component gallery to explore the library's
controls, layouts, data views, navigation, product patterns, and surfaces:

```bash
python -m examples.component_gallery
```

For a component-based weather app using static demo data, run:

```bash
python examples/weather_app.py
```

## Optional Rust layout core

The desktop Python runtime can use an optional PyO3 layout extension. It currently
accelerates simple `box`, `text`, `row`, `column`, `stack`, and non-lazy `scroll`
trees, including flex-wrapped layouts, weighted row/column children, and
per-child alignment with baseline handling. Responsive and adaptive variant
selection, native offset modifiers, and zoom transforms are also supported.
Automatic equal-track grids are supported, including explicit cell placement
and row/column spans.
Overlapping explicit cells retain the Python layout error behavior. Pixel and percentage dimensions,
mixed pixel/percentage constraints with runtime validation, flex bases, and
fitted background bounds are supported. Other unsupported features, including
lazy scroll collections, use the Python layout engine for item building and
measurement; native Rust computes the clamped visible-index window when available.
Desktop callers can use `LazyColumn(native_colors=...)` or
`LazyRow(native_colors=...)` for a Rust-owned source of fixed-color box items;
Rust selects and measures only visible items, while Python creates the retained
nodes used by interaction and painting. Arbitrary callable builders remain a
Python compatibility path.
Desktop SDL always uses the Rust Skia renderer; there is no Python Skia
fallback. The `YUKTARA_UI_RENDERER` setting is no longer needed, and selecting
`python-skia` is rejected. Set the desktop host's `renderer_backend="opengl"`
to use its GPU path; SDL CPU windows use its raster path, while SDL OpenGL
windows use Skia Ganesh directly on the window framebuffer, flush before swap,
and recreate the framebuffer surface on resize.
Both paths implement solid/rounded rectangles, strokes, lines, arcs, circles,
text, shaped glyph runs, clipping, opacity layers, gradients, shadows, SVG,
and image drawing. Backdrop blur and liquid-glass refraction are supported;
rounded-corner edges may differ from Python Skia's continuous-corner paths.
Rust image/SVG caches are bounded, and external SVG resources are rejected.
The CPU path also supports RGBA/PNG output. The Rust OpenGL path requires a
working SDL OpenGL context. The Rust extension is built during package
installation, so installing from source requires Rust and Cargo.
For unspanned paragraphs, the Rust extension can also select wrapped line ranges
when the active font backend supplies bulk glyph advances. Python continues to
resolve fonts, metrics, and paragraph layout. Desktop text measurement and
editing use Rust's Unicode grapheme segmentation for cluster boundaries. When
the configured primary face does not cover a script or emoji grapheme, the
default font configuration selects platform and CJK/emoji fallbacks where
those fonts are installed. When configured font files are available, Rustybuzz can shape through the existing
`HarfBuzzShaper` interface, and the Rust renderer paints shaped glyph runs with
native Skia. Rich-text span composition and custom line-break providers remain
on Python paths. Arbitrary Python lazy-item builders and their child
measurement also remain on Python; only fixed-color sources and visible-range
selection are native.
The web/Pyodide runtime continues to use Python. Python still owns the public
retained tree and checks it for changes on each pass; a compatible tree is
flattened into a persistent Rust-owned layout tree and rebuilt when its layout
configuration or child structure changes. Python still materializes layout
geometry and owns SDL3 windowing; the required Rust Skia backend owns its CPU
raster surface or (for SDL OpenGL windows) a Ganesh/OpenGL surface and drawing
operations. Android SDL and web/Pyodide continue to use their Python renderer
paths. This is an incremental migration, not a measured 20x performance result.

With Rust, Cargo, and the project environment installed, install the package
and build the extension from the repository root:

```powershell
python -m pip install -e ".[app]"
```

Compare the same workload with and without the native path:

```powershell
python scripts\benchmark_native.py
python scripts\benchmark_native.py --python-only
python scripts\benchmark_native.py --workload grid --sizes 250,1000
python scripts\benchmark_native.py --workload grid --sizes 250,1000 --python-only
```

Validate the portable Rust core and the optional Python/native parity path:

```powershell
cargo test --manifest-path rust\layout_core\Cargo.toml
python -m pytest -q tests\unit\test_rust_layout.py
```

## Development checks

```bash
python -m pytest -q tests/unit
python -m compileall -q src examples scripts
python -m build --wheel
```

CI includes the Python regression suite on Ubuntu, macOS, and Windows with
Python 3.10–3.15, a Chrome smoke job, and offscreen Skia gallery tests on
all three desktop platforms. Native SDL3 window tests still run separately.

## Documentation

Read [ARCHITECTURE.md](ARCHITECTURE.md) for package boundaries and
[the architecture audit](docs/architecture-audit.md) for current findings and
[the public API plan](docs/architecture/UI_UPGRADE_PLAN.md) for the proposed
Compose-inspired authoring contracts and migration gates.
[DEVELOPMENT_LOG.md](DEVELOPMENT_LOG.md) contains historical implementation
and verification records.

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
targets SDL's default framebuffer. The current CI workflow does not cover
native rendering, physical-device behavior, mixed-DPI multi-monitor handling,
IME, clipboard or native accessibility integration on every supported
operating system. Validate those capabilities on each target platform before
release. Native mobile builds cover the preview subset above.

## License

No open-source license has been selected. The source distribution remains
proprietary until Yuktara Technologies adds an explicit license.
