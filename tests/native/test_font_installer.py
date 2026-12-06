import pytest

from yuktara_ui.native.core import font_installer


def test_font_cache_respects_environment_override(monkeypatch, tmp_path):
    monkeypatch.setenv("YUKTARA_UI_FONT_CACHE", str(tmp_path / "fonts"))
    assert font_installer.font_cache_dir() == tmp_path / "fonts"


def test_installer_reuses_valid_cached_font_without_network(monkeypatch, tmp_path):
    monkeypatch.setenv("YUKTARA_UI_FONT_CACHE", str(tmp_path))
    filename, _ = font_installer._FONT_FILES["Material Symbols Outlined"]
    cached = tmp_path / filename
    cached.write_bytes(b"\x00\x01\x00\x00" + b"\x00" * 32)

    def fail_network(*args, **kwargs):
        raise AssertionError("cached font must not trigger a network request")

    monkeypatch.setattr(font_installer, "urlopen", fail_network)
    assert font_installer.ensure_material_symbol_font("Material Symbols Outlined") == str(cached)


def test_installer_rejects_invalid_download(monkeypatch, tmp_path):
    monkeypatch.setenv("YUKTARA_UI_FONT_CACHE", str(tmp_path))

    class Response:
        status = 200
        headers = {}

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self, limit):
            return b"not a font"

    monkeypatch.setattr(font_installer, "urlopen", lambda *args, **kwargs: Response())
    with pytest.raises(RuntimeError, match="Could not install"):
        font_installer.ensure_material_symbol_font("Material Symbols Rounded")
    assert not list(tmp_path.glob("*.ttf"))


def test_installer_rejects_unknown_family():
    assert font_installer.ensure_material_symbol_font("Unknown Font") is None


def test_install_all_styles_rejects_unknown_style():
    with pytest.raises(ValueError, match="Unknown Material Symbols styles"):
        font_installer.install_material_symbol_fonts(("outlined", "comic"))