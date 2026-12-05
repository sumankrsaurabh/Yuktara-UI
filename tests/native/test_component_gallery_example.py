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
