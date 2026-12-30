"""Small base class shared by the rebuilt native component library."""
from __future__ import annotations

from dataclasses import dataclass
from functools import wraps

from compose.composition_local import LocalTheme
from compose.modifier import Modifier
from core.mobile import mobile_build
from core.theme import NativeTheme
from layout import LayoutNode


class LayoutDimension:
    """Intrinsic fallback for controls that also lay out internal parts."""

    def __init__(self, default: float | None):
        self.default = default

    def __set_name__(self, owner, name):
        self.axis = {"width": 0, "height": 1}[name]

    def __get__(self, instance, owner):
        if instance is None:
            return self
        if instance.modifier is None:
            return self.default
        size = instance.modifier.content_size()[self.axis]
        # Percentages resolve during layout, after the parent is measured.
        return size if isinstance(size, (float, int)) else self.default


@dataclass(kw_only=True)
class WidgetComponent:
    modifier: Modifier | None = None
    key: str | None = None
    theme: NativeTheme | None = None

    def __init_subclass__(cls, **kwargs) -> None:
        super().__init_subclass__(**kwargs)
        build = cls.__dict__.get("build")
        if build is None or getattr(build, "_applies_component_modifier", False):
            return

        @wraps(build)
        def build_with_modifier(self, *args, **build_kwargs):
            # Child actions belong to this widget's tree, not the surrounding DSL slot.
            from reactivity._composition import _ACTIVE_LAYOUT_NODES
            token = _ACTIVE_LAYOUT_NODES.set(None)
            try:
                node = build(self, *args, **build_kwargs)
            finally:
                _ACTIVE_LAYOUT_NODES.reset(token)
            # A superclass builds the inner control. Only the outermost build
            # can safely wrap it, once all subclass styling and slots are ready.
            if type(self).build is not build_with_modifier or not isinstance(node, LayoutNode):
                return node
            if self.modifier is not None:
                node = self.modifier.apply(node, self.theme)
            capture = mobile_build.get()
            if capture is not None:
                capture.record(node, self)
            return node

        setattr(build_with_modifier, "_applies_component_modifier", True)
        setattr(cls, "build", build_with_modifier)

    def __post_init__(self) -> None:
        if self.theme is None:
            self.theme = LocalTheme.current
        if not isinstance(self.theme, NativeTheme):
            raise TypeError("theme must be a NativeTheme")
        if self.key is not None and not isinstance(self.key, str):
            raise TypeError("key must be a string or None")
        if self.modifier is not None and not isinstance(self.modifier, Modifier):
            raise TypeError("modifier must be a Modifier or None")

    # Retained internal controls own their local state. Public controls with a
    # change handler request a new value and let recomposition commit it.
    _controlled = False

    def _request_change(self, *values):
        if not self._controlled:
            return False
        self.on_change(*values)
        return True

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
