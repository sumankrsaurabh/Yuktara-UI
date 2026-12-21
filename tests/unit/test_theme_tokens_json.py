import json

import pytest

from core.colors import Color, ColorTheme


def test_color_theme_json_round_trip_preserves_custom_semantic_roles():
    theme = ColorTheme.for_palette("teal", "dark")
    payload = theme.to_dict()
    payload["colors"]["primary"] = "#123456"

    restored = ColorTheme.from_json(json.dumps(payload))

    assert restored.palette == "teal"
    assert restored.scheme == "dark"
    assert restored.colors.primary == Color.from_hex("#123456")
    assert ColorTheme.from_json(restored.to_json()) == restored


def test_color_theme_json_rejects_unknown_versions_and_incomplete_roles():
    payload = ColorTheme.for_scheme("light").to_dict()
    payload["version"] = 2
    with pytest.raises(ValueError, match="unsupported color token"):
        ColorTheme.from_json(json.dumps(payload))

    payload = ColorTheme.for_scheme("light").to_dict()
    del payload["colors"]["primary"]
    with pytest.raises(ValueError, match="every known semantic role"):
        ColorTheme.from_json(json.dumps(payload))
