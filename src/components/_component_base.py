"""Small base class shared by the rebuilt native component library."""
from __future__ import annotations

from dataclasses import dataclass
from functools import wraps

from compose.composition_local import LocalTheme
from core.mobile import mobile_build
from core.theme import NativeTheme
from layout import LayoutNode


@dataclass(kw_only=True)
class WidgetComponent:
    theme: NativeTheme | None = None
    key: str | None = None
    modifier: object | None = None

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        build = cls.__dict__.get("build")
        if build is None or getattr(build, "_applies_component_modifier", False):
            return

        @wraps(build)
        def build_with_modifier(self, *args, **build_kwargs):
            node = build(self, *args, **build_kwargs)
            capture = mobile_build.get()
            if capture is not None and isinstance(node, LayoutNode):
                capture.record(node, self)
            if not isinstance(node, LayoutNode) or self.modifier is None:
                return node
            marker = (id(self), id(self.modifier))
            if getattr(node, "_component_modifier_marker", None) == marker:
                return node
            result = self.apply_modifier(node)
            result._component_modifier_marker = marker
            return result

        setattr(build_with_modifier, "_applies_component_modifier", True)
        setattr(cls, "build", build_with_modifier)

    def __post_init__(self) -> None:
        if self.theme is None:
            self.theme = LocalTheme.current
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme")
        if self.key is not None and not isinstance(self.key, str):
            raise TypeError("key must be a string or None")
        if self.modifier is not None:
            if not hasattr(self.modifier, "apply"):
                raise TypeError("modifier must be a compose.modifier.Modifier or None")

    def apply_modifier(self, node):
        if self.modifier is not None:
            result = self.modifier.apply(node, self.theme)
            result._component_modifier_marker = (id(self), id(self.modifier))
            return result
        return node

    def as_component_instance(self, *, scheduler=None, on_invalidate=None, on_rebuild=None):
        """Bridge this declarative widget into a lifecycle-aware ComponentInstance."""
        from reactivity.component import ComponentInstance

        return ComponentInstance(
            self.build,
            scheduler=scheduler,
            on_invalidate=on_invalidate,
            on_rebuild=on_rebuild,
        )

    def build(self):
        raise NotImplementedError
