from backends.fonts import FontResolver
from core.typography import FALLBACK_FONT_FAMILIES, FontConfig


def test_font_path_resolution_is_cached_by_font_directory(monkeypatch):
    calls = []

    def resolve_path(family, config):
        calls.append((family, config))
        return "bundled-font.ttf"

    monkeypatch.setattr(FontResolver, "_bundled_font_path", staticmethod(resolve_path))
    resolver = FontResolver()
    config = FontConfig()

    assert resolver.font_path_for_family(config.family, config) == "bundled-font.ttf"
    assert resolver.font_path_for_family(config.family, config) == "bundled-font.ttf"
    assert len(calls) == 1

    monkeypatch.setenv("YUKTARA_UI_FONT_DIR", "custom-fonts")
    assert resolver.font_path_for_family(config.family, config) == "bundled-font.ttf"
    assert len(calls) == 2


def test_default_font_config_has_unicode_and_emoji_fallback_families():
    config = FontConfig()

    assert config.fallback_families == FALLBACK_FONT_FAMILIES
    assert "Noto Color Emoji" in config.fallback_families
    assert "Segoe UI Emoji" in config.fallback_families


def test_resolver_selects_emoji_and_script_fallback_runs(monkeypatch):
    resolver = FontResolver()
    faces = {
        "Primary": object(),
        "Noto Sans": object(),
        "Noto Color Emoji": object(),
    }

    monkeypatch.setattr(
        resolver,
        "_typeface",
        lambda family, _config: faces.get(family),
    )
    monkeypatch.setattr(
        FontResolver,
        "_supports_cluster",
        staticmethod(
            lambda face, cluster: (
                True
                if face is faces["Primary"] and all(ord(char) < 128 for char in cluster)
                else True
                if face is faces["Noto Sans"] and "漢" in cluster
                else True
                if face is faces["Noto Color Emoji"] and "\U0001f600" in cluster
                else False
            ),
        ),
    )

    config = FontConfig(
        family="Primary",
        fallback_families=("Noto Sans", "Noto Color Emoji"),
    )
    runs = resolver.resolve_runs(config, "A漢😀")

    assert [(run.text, run.family) for run in runs] == [
        ("A", "Primary"),
        ("漢", "Noto Sans"),
        ("😀", "Noto Color Emoji"),
    ]