"""Guards the public import surface so the package levels cannot drift apart."""
import yuktara_ui
import yuktara_ui.native as native
import yuktara_ui.native.widgets as widgets


def test_every_exported_name_resolves():
    for module in (yuktara_ui, native, widgets):
        missing = [name for name in module.__all__ if not hasattr(module, name)]
        assert not missing, f"{module.__name__}.__all__ lists unresolved names: {missing}"


def test_top_level_reexports_all_native_names():
    missing = sorted(set(native.__all__) - set(yuktara_ui.__all__))
    assert not missing, f"yuktara_ui is missing public names from yuktara_ui.native: {missing}"


def test_compose_runtime_helpers_are_available_from_package_root():
    compose_helpers = (
        "AnimationClock",
        "DEFAULT_CLOCK",
        "animate_float_as_state",
        "State",
        "Subscription",
        "RecomposeScope",
        "composable",
        "flush_recompositions",
        "mutable_state_of",
        "remember",
    )
    for name in compose_helpers:
        assert name in yuktara_ui.__all__
        assert getattr(yuktara_ui, name) is getattr(native, name)


def test_native_reexports_all_widget_names():
    missing = sorted(set(widgets.__all__) - set(native.__all__))
    assert not missing, f"yuktara_ui.native is missing widget exports: {missing}"


def test_exported_names_are_identical_objects():
    for name in native.__all__:
        assert getattr(yuktara_ui, name) is getattr(native, name), name


def test_all_lists_have_no_duplicates():
    for module in (yuktara_ui, native, widgets):
        names = list(module.__all__)
        assert len(names) == len(set(names)), f"duplicate names in {module.__name__}.__all__"


def test_version_is_exported():
    assert "__version__" in yuktara_ui.__all__
    assert isinstance(yuktara_ui.__version__, str) and yuktara_ui.__version__


def test_core_compatibility_module_reexports_legacy_names():
    from yuktara_ui.native.widgets import core

    for name in core.__all__:
        assert hasattr(core, name), name
    for legacy in ("_node", "_text_node", "Button", "IconButton", "TextField", "row", "column"):
        assert hasattr(core, legacy), legacy
    assert core.Button is widgets.Button
    assert core.TextField is widgets.TextField


def test_advanced_compatibility_module_reexports_legacy_names():
    from yuktara_ui.native.widgets import advanced

    for name in advanced.__all__:
        assert hasattr(advanced, name), name
        assert getattr(advanced, name) is getattr(widgets, name), name
    assert hasattr(advanced, "_insets")



def test_layout_primitives_are_available_from_legacy_core_modules():
    from yuktara_ui.native.widgets import advanced, core

    layout_names = (
        "Align", "SizedBox", "Container", "FlowRow", "FlowColumn",
        "GoldenSplit", "Grid", "GridItem", "GridOverlay", "Positioned", "Spacer",
    )
    for module in (core, advanced):
        for name in layout_names:
            assert name in module.__all__
            assert getattr(module, name) is getattr(widgets, name)
