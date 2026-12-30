"""Contract tests shared by the class and functional widget catalogs."""
from yuktara.theme import dp
from inspect import Parameter, signature

import pytest

from yuktara.ui import Modifier
from yuktara.ui import compose as ui
from yuktara.ui import material3 as widgets
from yuktara.ui.lifecycle import composable


@pytest.mark.parametrize("name", widgets.__all__)
def test_constructor_contract(name):
    import component
    import yuktara
    import yuktara.ui as public
    from layout import LayoutEngine, Rect

    function = getattr(widgets, name)
    for namespace in (ui, public, public.UI, component, yuktara):
        assert getattr(namespace, name) is function
    parameters = signature(function).parameters
    removed = {
        "width", "height", "min_width", "max_width", "min_height", "max_height",
        "flex", "weight", "full_width", "disabled", "variant", "sizing", "padding",
    }
    assert not removed.intersection(parameters)
    for shared in ("modifier", "key", "theme"):
        assert parameters[shared].kind is Parameter.KEYWORD_ONLY
    assert all(p.kind is not Parameter.VAR_KEYWORD for p in parameters.values())
    values = dict(on_click=lambda: None, label="Label", text="Title", title="Title",
                  content_description="Close", icon="x", checked=True,
                  on_checked_change=lambda value: None, image_vector=ui.Icons.Default.Home)
    args = {k: values[k] for k, p in parameters.items()
            if p.default is Parameter.empty and p.kind is not Parameter.VAR_POSITIONAL}
    if name.endswith("Button") and "text" in parameters:
        args["text"] = "Open"
    if name == "SegmentedButton":
        args["options"] = ("A", "B")
    node = function(**args, modifier=Modifier().padding(dp(3)).width(dp(200)))
    if hasattr(node, "build"):
        node = node.build()
    assert node.width == 200 and node.padding.top == 3
    inner, = node.children
    assert inner.width != 200
    LayoutEngine().layout(node, Rect(0, 0, 200, 100))


@pytest.mark.parametrize("factory", [
    lambda: widgets.Button(lambda: None, "OK", disabled=True),
    lambda: ui.Button(lambda: None, "OK", full_width=True),
    lambda: widgets.Box(background=0xFF000000),
    lambda: widgets.TextField(width=120),
    lambda: ui.LazyVerticalGrid(height=120),
    lambda: widgets.Slider(10, minimum=0, width=200),
])
def test_removed_constructor_forms_fail(factory):
    with pytest.raises(TypeError):
        factory()


def test_modifier_size_reaches_internal_parts_before_outer_wrappers():
    layout = Modifier().width(dp(210)).then(Modifier().width(dp(180)).padding(dp(8)).width(dp(300)))
    wrapper = ui.Slider(0.5, maximum=1, modifier=layout)
    slider, = wrapper.children
    assert wrapper.width == 300
    assert slider.width == slider.children[0].width == 180
    assert slider.children[1].left == 80
    field = ui.TextField("value", decoration=ui.FieldDecoration(helper_text="help"), modifier=Modifier().width(dp(192)))
    assert field.width == 192
    assert field.children[-1].width == 192


def test_scaffold_adopts_declared_slots_and_action_sequences():
    @composable
    def Screen():
        with ui.Column():
            ui.Scaffold(
                ui.BadgedBox(ui.Text("Inbox"), badge=ui.Badge("3")),
                top_bar=ui.TopAppBar("Mail", actions=(ui.Button(lambda: None, "Refresh"),)),
                bottom_bar=ui.BottomAppBar(actions=(ui.Text("Ready"),)),
            )

    scaffold, = Screen().children
    assert scaffold.accessibility_role == "application"
    top, body, bottom = scaffold.children
    assert top.children[-1].accessibility_label == "Refresh"
    assert len(body.children) == 2
    assert bottom.children[0].text == "Ready"
