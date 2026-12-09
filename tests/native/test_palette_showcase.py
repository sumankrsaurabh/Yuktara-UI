from __future__ import annotations

import pytest

from examples import palette_showcase


@pytest.mark.parametrize("palette", palette_showcase.PALETTES)
@pytest.mark.parametrize("scheme", palette_showcase.SCHEMES)
def test_palette_showcase_launches_existing_live_gallery(monkeypatch, palette, scheme):
    calls = []
    monkeypatch.setattr(palette_showcase, "run_app", lambda *args, **kwargs: calls.append((args, kwargs)))

    palette_showcase.main(["--palette", palette, "--scheme", scheme])

    assert len(calls) == 1
    args, kwargs = calls[0]
    assert callable(args[0])
    assert kwargs["title"] == f"Yuktara UI — {palette.title()} / {scheme}"
    assert kwargs["theme"].name == f"yuktara-{palette}-{scheme}"


def test_palette_showcase_defaults_to_teal_light(monkeypatch):
    calls = []
    monkeypatch.setattr(palette_showcase, "run_app", lambda *args, **kwargs: calls.append(kwargs))

    palette_showcase.main([])

    assert calls[0]["theme"].name == "yuktara-teal-light"


def test_palette_showcase_rejects_unknown_palette(monkeypatch):
    with pytest.raises(SystemExit):
        palette_showcase.main(["--palette", "purple"])
