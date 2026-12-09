# Native palette showcase

The project includes a live, interactive component gallery in
`examples/component_gallery.py`. Launch it with a selected brand palette and
appearance using:

```bash
python -m examples.palette_showcase
python -m examples.palette_showcase --palette teal --scheme light
python -m examples.palette_showcase --palette blue --scheme light
python -m examples.palette_showcase --palette teal --scheme dark
python -m examples.palette_showcase --palette blue --scheme dark-high-contrast
```

Supported palettes are `teal` and `blue`. Supported schemes are `light`,
`dark`, `light-high-contrast`, and `dark-high-contrast`.

This launcher intentionally reuses the existing native component gallery:
buttons, fields, selection controls, cards, layout primitives, data widgets,
navigation, overlays, forms, and platform integration examples are rendered by
the same SDL3 + Skia application path as the rest of the framework. The chosen
`NativeTheme` is supplied to `run_app`; component implementations are not
forked or duplicated per palette.

The automated test matrix checks all eight palette/scheme combinations and
verifies that the launcher passes the corresponding theme to the existing
gallery. These are API/launch regression tests, not pixel-golden screenshot
tests. Pixel-golden coverage should be added only after the renderer exposes a
stable, deterministic image-capture fixture across supported CI platforms.
