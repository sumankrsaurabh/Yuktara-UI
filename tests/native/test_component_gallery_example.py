from examples.component_gallery import ComponentGallery, PAGES
from yuktara_ui.native.layout import LayoutEngine, Rect


def _walk(node):
    yield node
    for child in node.children:
        yield from _walk(child)


def _find(root, text):
    return next(node for node in _walk(root) if node.text == text)


def test_component_gallery_navigates_and_lays_out_every_catalog_page():
    gallery = ComponentGallery()
    root = gallery.build()
    LayoutEngine().layout(root, Rect(0, 0, 1180, 820))

    for page in PAGES:
        _find(root, page).on_click(None)
        root = gallery.build()
        LayoutEngine().layout(root, Rect(0, 0, 1180, 820))
        assert _find(root, page)
        LayoutEngine().layout(root, Rect(0, 0, 1180, 820))


def test_component_gallery_uses_standard_glass_card_variant():
    root = ComponentGallery().build()
    LayoutEngine().layout(root, Rect(0, 0, 1180, 820))
    labels = [node.text for node in _walk(root) if node.text is not None]

    assert "Glass" in labels


def test_card_variant_examples_have_equal_space_and_content():
    root = ComponentGallery().build()
    LayoutEngine().layout(root, Rect(0, 0, 1366, 720))
    cards = [
        node for node in _walk(root)
        if node.kind == "column"
        and any(child.text in {"Outlined", "Glass", "Elevated"} for child in node.children)
    ]

    assert len(cards) == 3
    assert all(card.weight == 1 for card in cards)
    assert all(card.min_height >= 100 for card in cards)
    assert all(len(card.children) == 2 for card in cards)
    assert min(card.bounds.width for card in cards) > 300
    assert max(card.bounds.width for card in cards) - min(
        card.bounds.width for card in cards
    ) < 1



def test_component_gallery_uses_adopted_expanded_breakpoint_and_reflows():
    gallery = ComponentGallery()
    root = gallery.build()

    assert root.kind == "adaptive"
    assert [(width, height) for width, height, _child in root.adaptive_variants] == [
        (0, 0),
        (905, 0),
    ]

    engine = LayoutEngine()
    for width in (320, 599, 600, 904, 905, 1240, 1600, 1920):
        engine.layout(root, Rect(0, 0, width, 900))
        assert root.bounds.width == width
        assert root.bounds.height == 900



def test_component_gallery_pages_stay_inside_responsive_page_columns():
    from yuktara_ui.native import Grid, GridItem, LayoutRules, NativeTheme, Text, column

    gallery = ComponentGallery()
    theme = NativeTheme()
    engine = LayoutEngine()

    def check_bounds(node, left, right, context, inside_scroll=False):
        inside_scroll = inside_scroll or node.kind == "scroll"
        if not inside_scroll and node.bounds.width > 0:
            assert node.bounds.x >= left - 1, (
                f"{context}: {node.accessibility_label or node.text or node.kind} crosses left page edge at {node.bounds}"
            )
            assert node.bounds.right <= right + 1, (
                f"{context}: {node.accessibility_label or node.text or node.kind} crosses right page edge at {node.bounds}"
            )
        for child in node.children:
            check_bounds(child, left, right, context, inside_scroll)

    for width in (390, 768, 1024, 1366, 1920):
        metrics = LayoutRules().column_grid(width)
        for page in PAGES:
            page_root = column(Text(page), gallery._page(page), spacing=16)
            root = Grid.for_viewport(
                (GridItem(page_root, column_span=metrics.columns),),
                width,
                theme=theme,
            ).build()
            engine.layout(root, Rect(0, 0, width, 3000))
            for child in root.children:
                check_bounds(child, metrics.margin, width - metrics.margin, page)
