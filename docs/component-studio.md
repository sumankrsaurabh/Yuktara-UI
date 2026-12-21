# Yuktara Component Studio

Run `python examples/component_gallery.py` with the app dependencies installed.
Click **Inspect** for a larger preview, editable properties, the constructor and
a Python example. On smaller screens use **Browse** and the **Preview** and
**Properties** tabs.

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
