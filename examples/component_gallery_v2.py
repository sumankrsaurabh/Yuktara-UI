"""Refreshed, task-oriented native component gallery for Yuktara UI.

Run with: python -m examples.component_gallery_v2
The gallery composes the real production widgets from component_gallery.py;
it does not substitute HTML, screenshots, or mock controls.
"""
from __future__ import annotations

from examples.component_gallery import (
    ComponentGallery as _GalleryComponents,
    PAGES as _LEGACY_PAGES,
    PAGE_DESCRIPTIONS as _DESCRIPTIONS,
    THEME,
    _category_scroll,
)
from yuktara_ui import (
    AdaptiveLayout,
    AdaptiveVariant,
    Avatar,
    Badge,
    Button,
    Divider,
    ScrollView,
    Spacer,
    Text,
    column,
    row,
    run_app,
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
    "Inputs": "_controls",
    "Selection": "_controls",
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
            # Keep the input page focused on text-entry widgets.
            return content.children[0]
        if category == "Selection":
            # The existing controls page already contains the full selection set.
            return content.children[1]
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
                    Text("YUKTARA UI  /  COMPONENTS", role="caption"),
                    Text(category, role="headline"),
                    Text(description, role="body"),
                    row(
                        Badge("Native widgets", variant="success"),
                        Badge("Python API", variant="neutral"),
                        Badge("Adaptive layouts", variant="neutral"),
                        spacing=8,
                        wrap=True,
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
