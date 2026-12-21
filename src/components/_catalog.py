"""Compositional shells used for the long tail of the component catalog."""
from __future__ import annotations

from inspect import currentframe
from typing import Any

from compose.composition_local import LocalTheme
from core.theme import NativeTheme
from layout import Alignment, Insets, LayoutNode
from ._component_base import WidgetComponent
from ._base import _interactive, _row, _text_node
from .display import _as_node


class CatalogComponent(WidgetComponent):
    """Generic catalog shell; generated types do not add specialized behavior."""

    role = "surface"
    positional_fields = ("title",)

    def __init__(self, *args, theme=None, key=None, **kwargs):
        if len(args) > len(self.positional_fields):
            raise TypeError(f"{type(self).__name__} accepts at most {len(self.positional_fields)} positional values")
        WidgetComponent.__init__(self, theme=theme or LocalTheme.current, key=key)
        for name, value in zip(self.positional_fields, args):
            kwargs.setdefault(name, value)
        self.__dict__.update(kwargs)
        if "variant" in kwargs:
            self.variant = kwargs["variant"]
        if hasattr(self, "VARIANTS") and getattr(self, "variant", "default") not in self.VARIANTS:
            raise ValueError(f"Unsupported {type(self).__name__} variant")

    def build(self):
        t = self.theme
        title = getattr(self, "title", None) or getattr(self, "label", None) or getattr(self, "text", None)
        subtitle = getattr(self, "subtitle", None) or getattr(self, "description", None)
        value = getattr(self, "value", None)
        child = getattr(self, "child", None) or getattr(self, "content", None)
        children = getattr(self, "children", ()) or ()
        children = (children,) if not isinstance(children, (tuple, list)) else children
        icon_name = getattr(self, "icon", None)
        disabled = bool(getattr(self, "disabled", False))
        selected = bool(getattr(self, "selected", False))
        callback = getattr(self, "on_click", None)
        variant = getattr(self, "variant", "default")

        # The generated catalog types share argument conventions, but their
        # roles map to real controls instead of rendering as one generic card.
        if self.role == "field":
            from .text_input import TextField
            field = TextField(
                value="" if value is None else str(value),
                label=str(title or type(self).__name__),
                placeholder=str(getattr(self, "placeholder", "Enter value")),
                disabled=disabled,
                error=getattr(self, "error", None),
                width=getattr(self, "width", 280),
                on_change=getattr(self, "on_change", None),
                theme=t,
                key=self.key,
            )
            return field.build()

        if self.role == "progress":
            from .data_display import ProgressBar
            raw_value = value if value is not None else getattr(self, "progress", 35)
            try:
                progress_value = float(raw_value)
            except (TypeError, ValueError):
                progress_value = 35.0
            maximum = getattr(self, "maximum", 100)
            return ProgressBar(
                value=progress_value,
                maximum=maximum,
                label=str(title or type(self).__name__),
                theme=t,
                key=self.key,
            ).build()

        if self.role == "icon_button":
            from .button import IconButton
            return IconButton(
                icon=icon_name or "check",
                label=str(title or type(self).__name__),
                on_click=callback,
                variant=variant if variant in {"standard", "ghost", "filled", "tonal", "outlined"} else "outlined",
                disabled=disabled,
                theme=t,
                key=self.key,
            ).build()

        if self.role == "image":
            from .display import Image
            return Image(
                source=getattr(self, "source", None),
                width=getattr(self, "width", 220),
                height=getattr(self, "height", 128),
                alt=str(getattr(self, "alt", title or type(self).__name__)),
                radius=getattr(self, "radius", t.radius_large),
                theme=t,
                key=self.key,
            ).build()

        if self.role == "chart":
            # A compact, data-driven bar preview gives chart catalog entries a
            # real visual form while specialized chart APIs are implemented.
            values = getattr(self, "data", None) or (28, 54, 38, 78, 62, 92)
            clean_values = []
            for item in values:
                try:
                    clean_values.append(max(0.0, float(item)))
                except (TypeError, ValueError):
                    continue
            peak = max(clean_values, default=1.0) or 1.0
            bars = tuple(
                LayoutNode.box(
                    width=20,
                    height=max(8, 84 * item / peak),
                    radius=6,
                    background=t.primary if index == len(clean_values) - 1 else t.primary_soft,
                )
                for index, item in enumerate(clean_values)
            )
            chart_node = LayoutNode.column(
                _text_node(str(title or type(self).__name__), color=t.foreground,
                    size=t.type_title_medium, weight="semibold", font=t.font,
                           wrap=False),
                LayoutNode.row(*bars, spacing=8, height=96,
                               cross_align=Alignment.END),
                spacing=t.space_2,
                padding=Insets.all(t.space_3),
                background=t.surface,
                border_color=t.outline_variant,
                border_width=1,
                radius=t.radius_large,
                key=self.key,
                accessibility_role="image",
                accessibility_label=str(title or type(self).__name__),
            )
            chart_node.shadow_elevation = 1
            return chart_node

        if self.role == "media":
            from .button import IconButton
            preview = LayoutNode.box(
                width=getattr(self, "width", 260),
                height=getattr(self, "height", 144),
                background=t.surface_container_high,
                radius=t.radius_large,
                accessibility_role="group",
                accessibility_label=str(title or type(self).__name__),
            )
            play = IconButton("circle", "Play", on_click=callback,
                              variant="filled", theme=t).build()
            preview.children.append(LayoutNode.box(play, align=Alignment.CENTER))
            caption = _text_node(str(title or type(self).__name__), color=t.foreground,
                                 size=t.type_body_small, font=t.font, wrap=False)
            return LayoutNode.column(preview, caption, spacing=t.space_1,
                                     key=self.key, accessibility_role="group")

        if self.role == "text":
            return _text_node(
                str(title if title is not None else value if value is not None else type(self).__name__),
                color=t.muted if variant == "muted" else t.foreground,
                size=getattr(self, "size", t.type_body_medium),
                weight=getattr(self, "weight", "normal"),
                font=t.font,
                wrap=True,
                role="text",
                key=self.key,
            )

        if self.role == "dot_badge":
            color = t.danger if variant in {"danger", "error"} else t.primary
            return LayoutNode.box(
                width=getattr(self, "size", 10),
                height=getattr(self, "size", 10),
                background=color,
                radius=t.radius_pill,
                key=self.key,
                accessibility_role="status",
                accessibility_label=str(title or "New notification"),
            )

        body = []
        if icon_name:
            from .display import Icon
            body.append(Icon(icon_name, size=20, color=t.primary, theme=t).build())
        if title is not None:
            color = t.danger if variant in {"danger", "error"} else t.foreground
            body.append(_text_node(str(title), color=color, size=t.type_title_medium,
                                   weight="semibold", font=t.font, vertical_align="center",
                                   wrap=False, key=self.key))
        if subtitle:
            body.append(_text_node(str(subtitle), color=t.muted, size=t.type_body_small,
                                   font=t.font, vertical_align="center", wrap=True))
        if value is not None:
            body.append(_text_node(str(value), color=t.primary, size=t.type_body_medium,
                                   weight="semibold", font=t.font, vertical_align="center", wrap=False))
        if child is not None:
            body.append(_as_node(child))
        body.extend(_as_node(item) for item in children)
        if not body:
            body.append(LayoutNode.box(width=0, height=0))

        if self.role in {"badge", "chip", "status", "tag"}:
            label = str(title if title is not None else value if value is not None else "")
            fg, bg = t.primary, t.primary_soft
            if variant in {"danger", "error"}:
                fg, bg = t.danger, t.danger_soft
            elif variant in {"success", "online"}:
                fg, bg = t.success, t.success_soft
            elif variant in {"warning", "pending"}:
                fg, bg = t.warning_text, t.warning_soft
            elif variant == "default" and self.role in {"chip", "tag"} and not selected:
                fg, bg = t.foreground, t.surface_container_low
            if self.role == "badge":
                node = _text_node(label, color=fg, size=t.type_label_small,
                                  weight="semibold", font=t.font, align="center",
                                  vertical_align="center", padding=Insets.symmetric(vertical=3, horizontal=t.space_2),
                                  background=bg, radius=t.radius_pill, wrap=False,
                                  role="status", label=label, key=self.key)
            else:
                node = _row(*body, spacing=t.space_1,
                            padding=Insets.symmetric(vertical=t.space_1, horizontal=t.space_3),
                            background=t.primary_soft if selected else bg,
                            border_color=t.primary if selected else (t.outline_variant if variant == "default" else None),
                            border_width=1 if (selected or variant == "default") else 0,
                            radius=t.radius_pill,
                            accessibility_role="button" if callback else "text",
                            accessibility_label=label, key=self.key)
            return _interactive(node, t, disabled=disabled, on_click=callback)

        if self.role in {"button", "link"}:
            from .button import Button
            return Button(str(title or "Action"), on_click=callback,
                          variant="primary" if variant == "primary" else "outline",
                          disabled=disabled, icon=icon_name, theme=t, key=self.key).build()

        horizontal = self.role in {"row", "toolbar", "navigation", "list_item"}
        factory = LayoutNode.row if horizontal else LayoutNode.column
        panel = self.role in {"surface", "card", "panel", "dialog", "well", "list_item"}
        is_dialog = self.role == "dialog"
        background = getattr(self, "background", None)
        if panel and background is None:
            background = t.surface
        node = factory(
            *body,
            spacing=t.space_2,
            width=getattr(self, "width", None),
            height=getattr(self, "height", None),
            padding=getattr(self, "padding", None) or Insets.all(t.space_4 if is_dialog else (t.space_3 if panel else 0)),
            cross_align=Alignment.CENTER if horizontal else Alignment.STRETCH,
            background=(t.primary_soft if selected and panel else background),
            radius=t.radius_extra_large if is_dialog else (t.radius_large if panel else t.radius_medium),
            border_color=t.primary if selected and panel else t.outline_variant if panel else None,
            border_width=1 if panel else 0,
            key=self.key,
            accessibility_role="button" if callback or self.role in {"chip", "navigation", "list_item"} else "group",
            accessibility_label=str(title) if title is not None else None,
            accessibility_disabled=disabled,
            accessibility_selected=selected if self.role in {"chip", "navigation", "list_item"} else None,
        )
        if is_dialog:
            node.shadow_elevation = 4
        elif self.role in {"surface", "card", "panel"}:
            node.shadow_elevation = 1
        if self.role in {"chip", "tag"}:
            node.background = t.primary_soft if selected else t.surface_container
            node.radius = t.radius_pill
            node.padding = Insets.symmetric(vertical=t.space_1, horizontal=t.space_2)
        if self.role == "utility":
            node.background = None
            node.border_width = 0
            node.padding = Insets.all(0)
            node.accessibility_role = getattr(self, "accessibility_role", "group")
        if self.role in {"surface", "card", "panel", "dialog", "well"} and not callback:
            return node
        return _interactive(node, t, disabled=disabled, on_click=callback)


def component_type(name: str, role: str = "surface", positional: tuple[str, ...] = ("title",)):
    """Create a catalog shell whose qualified module is its declaring module."""
    caller = currentframe().f_back
    module = caller.f_globals.get("__name__", "component.catalog") if caller else "component.catalog"
    attrs = {
        "__module__": module,
        "role": role,
        "positional_fields": positional,
    }
    if role in {"badge", "chip", "status", "tag", "dot_badge"}:
        attrs["VARIANTS"] = frozenset({"default", "primary", "secondary", "success", "warning", "danger", "error", "online", "pending"})
    return type(name, (CatalogComponent,), attrs)


__all__ = ["CatalogComponent", "component_type"]
