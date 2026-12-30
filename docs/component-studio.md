# Yuktara Component Studio

Run `python examples/component_gallery.py` with the app dependencies installed.
Use **Grid view** to interact with live examples or **List view** to scan names
and categories. Select a component name to open its preview, properties, API and
Python example. Select the star to pin it to Favorites. The arrows above and
below the results switch pages.

On smaller screens, the menu opens navigation and search. Switch between
**Preview** and **Properties** while editing. Replay rebuilds the current
example with its edits. Reset restores the original settings.

Search by name or property such as `loading` or `visible_columns`.
Ctrl+Left and Ctrl+Right navigate results. Ctrl+K opens commands.
Ctrl+B toggles compact navigation. Pin favorites or open Review to record
feedback. Recent views, pins, reviews and saved appearance use the existing
workspace. Property edits last for the current session.

## Adding components

1. Export the public object in `src/components/__init__.py` and its `__all__`.
   Check the defining module in `GROUPS` in `src/components/_studio.py`.
   Use `SPECIAL` for exceptions.
2. Register a recipe such as `sample("MyButton", label="Publish", on_click=CALL)`.
   Use immutable literals or `Child("Text", ("Publish",))` for nested controls.
   Use `sample("MyControl")` for suitable defaults. Never store built nodes.
3. For platform dependencies use a named `Host` argument and supply it in
   `gallery.preview_hosts`. The example defines a function accepting that
   dependency. Missing services produce an availability message. Add a fixture
   for the new service in `tests/unit/test_studio.py`.
4. Document behavior in the class docstring. Add parameter guidance to `HELP`
   and validated choices to `editable`. For new argument shapes extend source
   generation and preview construction together.
5. Run `python -m pytest tests/unit/test_studio.py tests/unit/test_component_gallery.py`.
   Check interaction and rendering in both themes. Install the optional `codes`
   extra for QR and barcode previews.

Preview availability describes what Studio can demonstrate. It does not certify
native platform behavior or feature completeness.

## Project theme

Edit [src/themes/project.py](../src/themes/project.py) and restart the gallery.
Choose the primary family with `FONT_FAMILY`. The bundled choices are `Inter`
and `Source Sans 3`. Set `LIGHT_COLORS` and `DARK_COLORS` with packed ARGB
colors. Each `TYPOGRAPHY` entry pairs a size with a line height, such as
`("16sp", "24sp")` for body text. Set `SHAPES` with corner radii like `"24dp"`.

The defaults apply to `NativeTheme.light()`, `NativeTheme.dark()` and system
appearance. For a local variation, pass `theme.with_overrides(primary=0xFF075FCB)`
to a component. To use the original palette, use `NativeTheme.for_palette("indigo")`.
