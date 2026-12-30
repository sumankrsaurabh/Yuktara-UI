"""Namespace form of the public composables."""


class _UINamespace(type):
    def __getattr__(cls, name):
        from yuktara.ui import compose
        if name in compose.__all__:
            return getattr(compose, name)
        raise AttributeError(name)


class UI(metaclass=_UINamespace):
    """Expose the same functions as yuktara.ui without a second implementation."""


__all__ = ["UI"]
