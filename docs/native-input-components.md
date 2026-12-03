# Native input components (2.3)

Yuktara UI 2.3 adds native text entry, selection, range control and tab
navigation. These components create ordinary `LayoutNode` instances and use
the shared layout engine, painter, normalized SDL3 events and accessibility
semantics.

## TextField

```python
from yuktara_ui.native import TextField
from yuktara_ui.native.platform import SDL3Window

window = SDL3Window("Form", 800, 600)
name = TextField(
    value="",
    placeholder="Your name",
    width=280,
    clipboard=window,  # optional Ctrl+C / Ctrl+V service
    text_input=window,  # SDL3 text input and IME composition service
    on_change=lambda value: print("name:", value),
    on_submit=lambda value: print("submitted:", value),
)
root = name.build()
```

Supported editing operations include committed text input, Backspace/Delete,
Left/Right, Home/End, Ctrl+A, Shift+Arrow selection replacement and Enter to
submit. `max_length`, `disabled` and `read_only` are supported. Input-method
pre-edit composition, OS clipboard integration, visual selection highlighting
and shaped-glyph hit testing are separate follow-up work.

## TextArea

`TextArea` shares the TextField editing model and enables newlines, wrapping and
basic Up/Down line navigation. Its default height is 128 logical pixels.

```python
from yuktara_ui.native import TextArea

notes = TextArea("", placeholder="Write notes...", height=160)
```

## Dropdown

```python
from yuktara_ui.native import Dropdown

period = Dropdown(
    ("Daily", "Weekly", "Monthly"),
    value="Weekly",
    label="Billing period",
    helper_text="Choose how often you want to be billed",
    on_change=lambda value: print(value),
)
```

Dropdown shares the text-field visual language: a persistent optional label,
consistent control geometry, explicit hover and keyboard-focus borders, and
inline helper or error messaging. Keep the label visible after a selection;
use the placeholder only as an unselected prompt. Error messaging takes
precedence over helper text and uses the theme danger role.

The trigger toggles the option list. Enter/Space opens it; Up/Down changes the
active option; Home/End jump to the first/last option; Enter selects; Escape
closes. Selected and keyboard-active options have distinct semantics and
visual treatment. Without an attached runtime manager, the options remain
inline for standalone layout compatibility.


To render the options in the floating overlay layer, attach the runtime manager
before the runtime is started. The menu is anchored to the trigger, clamps to
the viewport, supports bounded scrolling and moves the active keyboard option
into view:

```python
dropdown.attach_overlay_manager(runtime.overlays)
```

## Slider

```python
from yuktara_ui.native import Slider

zoom = Slider(value=70, minimum=0, maximum=100, step=5, label="Zoom")
```

The slider supports pointer dragging, keyboard arrows, Home/End, disabled
state and semantic values. Drag capture continues while the pointer moves
outside the original slider bounds.

## Tabs and SegmentedControl

```python
from yuktara_ui.native import Tabs, TabItem, Label, SegmentedControl

tabs = Tabs((
    TabItem("General", Label("General settings")),
    TabItem("Advanced", Label("Advanced settings")),
), value="General")

layout = SegmentedControl(("Day", "Week", "Month"), value="Week")
```

Tabs accept labels, native widgets or `LayoutNode` content. Left/Right selects
adjacent enabled tabs. SegmentedControl is a mutually-exclusive horizontal
selection with arrow-key navigation.

## Keyboard focus and repaint

`InputDispatcher` now tracks focus, handles Tab/Shift+Tab traversal, forwards
KEY_DOWN and TEXT_INPUT to the focused control, and activates focused clickable
controls with Enter/Space. Pointer-down captures a target until pointer-up so
drag controls continue receiving motion. `NativeRuntime` repaints after key,
text and captured-pointer changes.

## Validation and platform limits

The component tests use injected normalized events and a recording renderer.
They verify the Python widget and event-routing behavior, not native operating
system text services. SDL3 ABI/event structure validation and real Skia/SDL3
window testing remain platform-integration tasks.
