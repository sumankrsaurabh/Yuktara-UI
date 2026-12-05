# Native cards and radio groups

## Card

`Card` is a content surface by default. It supports outlined, filled, flat,
elevated and glass variants, theme-based spacing, and a selected state.

Use `on_click` only when the whole card is one action. An accessible name is
required for clickable cards:

```python
from yuktara_ui.native import Card, Label

project = Card(
    (Label("Project Atlas"), Label("Last updated today")),
    on_click=lambda event: open_project(),
    accessibility_label="Open Project Atlas",
)
```

Interactive cards expose button semantics, keyboard focus, hover and pressed
feedback, and disabled state. Selected cards use a stronger surface/border
treatment and a visible check marker, plus selected semantics. Disabled cards
remain visible but do not respond to pointer or keyboard activation.

Do not put a second interactive control inside a clickable card: nested
buttons, radios or links create ambiguous activation and invalid interaction
hierarchies. For cards with independent actions, leave the Card non-clickable
and put the actions on their own child controls. Use the parent Grid or
responsive layout to arrange cards; keep card content intrinsic rather than
forcing one global fixed height. For loading content, place skeleton/placeholder
widgets inside the card so the placeholder mirrors the real content structure.

## RadioGroup

A radio group is for a small set of mutually exclusive options. It exposes a
group label, helper and error text, required/invalid semantics, option
descriptions, and an optional card-row presentation:

```python
from yuktara_ui.native import RadioGroup

delivery = RadioGroup(
    ("Standard", "Express"),
    value="Standard",
    label="Delivery method",
    helper_text="Choose one delivery option",
    descriptions={
        "Standard": "Arrives in 5–7 days",
        "Express": "Arrives in 1–2 days",
    },
    card_style=True,
    required=True,
    on_change=lambda value: print(value),
)
```

The group is one Tab stop. Arrow keys move and select options; Home and End
move to the first and last option; Space confirms the active option. The whole
option row, including its description, is clickable. Card-style options use
the radio dot, selected border and surface tint together, so selection is not
communicated by color alone. Hover, pressed, focus, disabled and error states
are distinct. The group label is announced as the radiogroup name, its value mirrors the
currently selected option, and each option exposes its label and optional
description.

Prefer a vertical stack for most groups. Use a horizontal layout only for short
labels and compact option sets. For long option lists, use a dropdown or
searchable selector instead of a wall of radio choices.
