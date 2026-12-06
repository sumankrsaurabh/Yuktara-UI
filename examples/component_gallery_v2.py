"""Refreshed, task-oriented native component gallery for Yuktara UI.

Run with: python -m examples.component_gallery_v2
The gallery composes the real production widgets from component_gallery.py;
it does not substitute HTML, screenshots, or mock controls.
"""
from __future__ import annotations

from examples.component_gallery import (
    ComponentGallery as _GalleryComponents,
    THEME,
    _category_scroll,
    _sample,
    _section,
)
from yuktara_ui import (
    AdaptiveLayout,
    AdaptiveVariant,
    Avatar,
    Badge,
    Button,
    Divider,
    DatePicker,
    Calendar,
    CustomPaint,
    LinearGradient,
    RadialGradient,
    ScrollView,
    Spacer,
    Text,
    column,
    row,
    stack,
    run_app,
)

def _paint_gallery_hero(canvas):
    """Paint the gallery's vivid native gradient hero without raster assets."""
    width = canvas.bounds.width
    height = canvas.bounds.height
    canvas.draw_linear_gradient_rect(
        0, 0, width, height,
        LinearGradient((0xFF5526C8, 0xFF285FE8, 0xFF08A6B7)),
        radius=24,
    )
    canvas.draw_radial_gradient_rect(
        0, 0, width, height,
        RadialGradient((0x70FF79C6, 0x00FF79C6), width * 0.82, height * 0.12, max(width * 0.42, 1)),
        radius=24,
    )


CATEGORIES = (
    ("Overview", "A curated tour of the system"),
    ("Surfaces", "Cards, elevation, glass and type"),
    ("Actions", "Buttons, chips and commands"),
    ("Inputs", "Text entry and form fields"),
    ("Selection", "Choices, toggles and values"),
    ("Layout", "Composition and responsive structure"),
    ("Data", "Tables, lists and hierarchy"),
    ("Feedback", "Status, progress and alerts"),
    ("Navigation", "Navigation patterns and wayfinding"),
    ("Overlays", "Dialogs, sheets and popovers"),
    ("More", "Additional components and platform APIs"),
)

_PAGE_BUILDERS = {
    "Overview": "_overview",
    "Surfaces": "_surfaces",
    "Actions": "_actions",
    "Inputs": "_inputs",
    "Selection": "_selection",
    "Layout": "_layout",
    "Data": "_data",
    "Feedback": "_patterns",
    "Navigation": "_navigation",
    "Overlays": "_overlays",
    "More": "_more",
}


class ComponentGalleryV2(_GalleryComponents):
    """A calmer, more discoverable shell around the real native components."""

    def _build_page(self, category: str):
        builder = getattr(self, _PAGE_BUILDERS[category])
        content = builder()
        if category == "Inputs":
            return column(
                content,
                _section(
                    "Date and calendar controls",
                    _sample("Date picker", DatePicker(placeholder="Choose a date")),
                    _sample("Calendar", Calendar()),
                ),
                spacing=20,
            )
        return content

    def render(self):
        active = self.state("Overview", key="gallery-v2-category")
        category = active.value
        description = dict(CATEGORIES)[category]

        def choose(name: str):
            active.value = name

        navigation = [
            Button(
                name,
                variant="primary" if category == name else "ghost",
                size="small",
                on_click=lambda _event, value=name: choose(value),
            )
            for name, _ in CATEGORIES
        ]

        sidebar = column(
            row(
                Avatar("Yuktara UI", initials="Y"),
                column(
                    Text("Yuktara", role="title"),
                    Text("UI SYSTEM", role="caption"),
                    spacing=1,
                ),
                spacing=10,
            ),
            Divider(),
            Text("LIBRARY", role="caption"),
            *navigation,
            Spacer(),
            Divider(),
            Badge("SDL3 · Skia", variant="success"),
            Text("Python-first · Native", role="caption"),
            width=212,
            padding=16,
            spacing=8,
        )

        def content_pane(compact: bool):
            page = ScrollView(
                column(
                    stack(
                        CustomPaint(
                            painter=_paint_gallery_hero,
                            width="100%",
                            height=188,
                            accessibility_label="Purple, blue and teal gradient gallery banner",
                        ),
                        column(
                            Text("YUKTARA UI  /  COMPONENTS", role="caption", color=0xFFE9E8FF),
                            Text(category, role="headline", color=0xFFFFFFFF),
                            Text(description, role="body", color=0xFFF1F4FF),
                            row(
                                Badge("Native widgets", variant="success"),
                                Badge("Python API", variant="neutral"),
                                Badge("Adaptive layouts", variant="neutral"),
                                spacing=8,
                                wrap=True,
                            ),
                            padding=22,
                            spacing=8,
                        ),
                        width="100%",
                        height=188,
                    ),
                    Divider(),
                    self._build_page(category),
                    spacing=18,
                    padding=4,
                ),
                height=360,
            ).build()
            page.key = "gallery-v2-page-scroll"
            page.height = None
            page.weight = 1.0
            page.flex_basis = 0.0
            pane = column(
                page,
                height="100%",
                padding=14 if compact else 30,
                spacing=12,
            )
            pane.weight = 1.0
            pane.flex_basis = 0.0
            pane.min_width = 0.0
            return pane

        compact = column(
            row(
                Avatar("Yuktara UI", initials="Y"),
                Text("Yuktara UI", role="title"),
                Spacer(),
                Badge("Components", variant="neutral"),
                spacing=8,
            ),
            _category_scroll([
                Button(
                    name,
                    variant="primary" if category == name else "ghost",
                    size="small",
                    on_click=lambda _event, value=name: choose(value),
                )
                for name, _ in CATEGORIES
            ]),
            Divider(),
            content_pane(True),
            width="100%",
            height="100%",
            padding=8,
            spacing=8,
        )

        expanded = row(
            sidebar,
            Divider(vertical=True),
            content_pane(False),
            width="100%",
            height="100%",
            spacing=0,
        )
        return AdaptiveLayout(
            variants=(
                AdaptiveVariant(0, 0, compact),
                AdaptiveVariant(905, 0, expanded),
            ),
            theme=THEME,
        ).build()


def main() -> None:
    run_app(ComponentGalleryV2().build, title="Yuktara UI · Components")


if __name__ == "__main__":
    main()
