# Font-based icons

Yuktara UI supports local font glyphs as an alternative to vector/SVG icons.
The renderer uses Skia text drawing and the same font resolver as the native
text system. Material Symbols are fetched once on first use, cached locally,
and rendered offline thereafter; no web view or per-icon image asset is used.

## Material Symbols

Material Symbols are installed automatically on first use. Yuktara downloads the
requested official Google Fonts variable TTF into a user-scoped cache; no
administrator permission or system-wide font installation is required. The
three styles (Outlined, Rounded and Sharp) are fetched only when first used.
After the first successful download, rendering is fully offline.

```python
from yuktara_ui import MaterialIcon

home = MaterialIcon("home")  # installs Outlined on first render
rounded_search = MaterialIcon("search", style="rounded")
sharp_settings = MaterialIcon("settings", style="sharp")
```

To preinstall all three styles during app setup:

```python
from yuktara_ui import install_material_symbol_fonts

install_material_symbol_fonts()
```

Applications can still supply a local font path to pin their own font version:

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
`Material Symbols Rounded` and `Material Symbols Sharp`. Set
`YUKTARA_UI_FONT_CACHE` to override the cache directory. If the machine is
offline and no cached font exists, Yuktara falls back to a matching system
font if available. Downloads are bounded to 16 MiB and validated as
TrueType/OpenType before atomic placement.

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
