"""Exercise the actual desktop painter where the Skia dependency is installed."""
import pytest

from compose.runtime import NativeRuntime
pytest.importorskip("examples.component_gallery")
from examples.component_gallery import GALLERY_PAGES, build_component_gallery
from rendering import RenderSize, SkiaRenderer


@pytest.mark.parametrize("page", GALLERY_PAGES)
def test_skia_gallery(monkeypatch, page):
    pytest.importorskip("skia")
    monkeypatch.setenv("YUKTARA_UI_NO_AUTO_INSTALL", "1")
    renderer = SkiaRenderer(RenderSize(1320, 850))
    runtime = NativeRuntime(lambda: build_component_gallery(initial_page=page), renderer, 1320, 850)
    runtime.start()
    try:
        assert runtime.frame_count > 0
        assert renderer.to_png_bytes().startswith(b"\x89PNG")
    finally:
        runtime.stop()
