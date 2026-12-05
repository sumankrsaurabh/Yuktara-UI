# Native surface elevation

## Physical surface elevation

Native `Surface` accepts `elevation_level=0..5`. Level 0 is flat; higher
levels render two soft Skia shadow contributions (ambient and directional key)
behind the same superellipse path used by the surface fill and clipping:

```python
from yuktara_ui import Surface, Text

panel = Surface(
    [Text("Project overview")],
    variant="base",
    elevation_level=2,
    padding=24,
)
```

Elevation is intentionally opt-in. It is not applied to every card or container:
use it to express meaningful layering (menus, floating panels, dialogs and
selected overlays), not as decoration on every surface. The shadow API validates
levels from 0 through 5 and remains backend-optional; renderers without shadow
support keep the surface content usable without raising.
