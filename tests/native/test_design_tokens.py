from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

from yuktara_ui import _generated_design_tokens as tk

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "yuktara_ui" / "native" / "design_tokens.json"


def _load_generator():
    spec = importlib.util.spec_from_file_location("generate_design_tokens",
                                                  ROOT / "tools" / "generate_design_tokens.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_generated_constants_match_the_token_source():
    gen = _load_generator()
    assert gen.TARGET.read_text(encoding="utf-8") == gen.render(gen.collect())


def test_generator_rejects_malformed_tokens(tmp_path):
    gen = _load_generator()
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps({"color": {"x": {"$type": "color", "$value": "red"}}}))
    with pytest.raises(gen.TokenError, match="color must be"):
        gen.collect(bad)
    bad.write_text(json.dumps({"a": {"b-c": {"$type": "number", "$value": 1}},
                               "a-b": {"c": {"$type": "number", "$value": 2}}}))
    with pytest.raises(gen.TokenError, match="collides"):
        gen.collect(bad)
    bad.write_text(json.dumps({"a": {"x": {"$value": "1px"}}}))
    with pytest.raises(gen.TokenError, match="missing"):
        gen.collect(bad)


def test_spacing_scale_is_the_standard_4px_grid_plus_one_documented_legacy_step():
    scale = [getattr(tk, f"TOKEN_SPACING_{i}") for i in range(10)]
    assert scale == [0, 4, 8, 12, 16, 24, 32, 48, 64, 96]
    assert tk.TOKEN_SPACING_LEGACY_SPACE_10 == 40


def test_control_and_target_tokens_follow_the_guidelines():
    assert (tk.TOKEN_CONTROL_HEIGHT_SM, tk.TOKEN_CONTROL_HEIGHT_MD, tk.TOKEN_CONTROL_HEIGHT_LG) == (32, 40, 48)
    assert tk.TOKEN_CONTROL_TARGET_TOUCH == 48
    assert tk.TOKEN_CONTROL_TARGET_POINTER == 32
    assert (tk.TOKEN_ICON_SM, tk.TOKEN_ICON_MD, tk.TOKEN_ICON_LG, tk.TOKEN_ICON_XL) == (16, 20, 24, 32)


def test_no_type_role_is_below_the_12px_minimum_and_line_heights_are_even():
    data = json.loads(SOURCE.read_text(encoding="utf-8"))["typography"]
    for name, token in data.items():
        px = float(token["$value"].removesuffix("px"))
        if name.endswith("line-height"):
            assert px % 2 == 0, name  # guideline h3/h4 use 30 and 26
            assert px > float(data[name.removesuffix("-line-height")]["$value"].removesuffix("px"))
        else:
            assert px >= 12, name


def test_breakpoints_motion_and_feedback_match_the_guidelines():
    assert [tk.TOKEN_BREAKPOINT_XS, tk.TOKEN_BREAKPOINT_SM, tk.TOKEN_BREAKPOINT_MD,
            tk.TOKEN_BREAKPOINT_LG, tk.TOKEN_BREAKPOINT_XL] == [0, 600, 905, 1240, 1600]
    assert [tk.TOKEN_MOTION_INSTANT, tk.TOKEN_MOTION_FAST, tk.TOKEN_MOTION_BASE, tk.TOKEN_MOTION_SLOW] == [75, 150, 250, 400]
    assert tk.TOKEN_MOTION_EASING_STANDARD == "ease_out_cubic"
    assert tk.TOKEN_FEEDBACK_TOAST_DURATION == 5000
    assert tk.TOKEN_SHAPE_FULL >= 999
