# Font-based icons

Yuktara UI supports local font glyphs as an alternative to vector/SVG icons.
The renderer uses Skia text drawing and the same font resolver as the native
text system. Icons are rendered offline; no web view, network request or
per-icon image asset is involved.

## Material Symbols

Install a Google Material Symbols font on the target machine, or ship the
licensed font file with your application and pass its path:

```python
from yuktara_ui import MaterialIcon, row

toolbar = row(
    MaterialIcon("home", size=24, style="outlined",
                font_path="assets/MaterialSymbolsOutlined.ttf"),
    MaterialIcon("search", size=24, style="rounded",
                font_path="assets/MaterialSymbolsRounded.ttf"),
    MaterialIcon("settings", size=24, style="sharp",
                font_path="assets/MaterialSymbolsSharp.ttf"),
)
```

The default font family names are `Material Symbols Outlined`,
`Material Symbols Rounded` and `Material Symbols Sharp`. If the font is
installed and registered with the operating system, `font_path` can be
omitted. Explicit paths are recommended for portable applications because
they remove host font-installation assumptions.

The current built-in name map covers common navigation, action, status and
file icons. Unknown names raise a clear `ValueError`; they do not silently
render a missing-glyph square. The map can be extended as the component
catalogue grows.

## Any icon font

Use `FontIcon` when an application owns a different icon font or wants to
address a glyph directly:

```python
from yuktara_ui import FontIcon

FontIcon(
    glyph="\\ue900",
    font_family="Yuktara Brand Icons",
    font_path="assets/yuktara-icons.ttf",
    size=22,
    color=0xFF2457A6,
    label="Yuktara",
)
```

A label exposes meaningful icons to accessibility APIs. Decorative icons
without a label are hidden from the accessibility tree. `Icon` remains the
existing bundled Lucide vector component and does not change behavior.

## Packaging

Yuktara UI deliberately does not silently download fonts. Applications that
redistribute Material Symbols must follow Google's current font licence and
include the relevant notices. Put the font file in the application package
and resolve its path relative to the application assets at runtime.
