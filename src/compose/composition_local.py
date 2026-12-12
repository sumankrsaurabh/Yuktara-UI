"""Tree-scoped values used while composing native UI nodes."""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from typing import Any, Callable, Generic, Iterator, Mapping, TypeVar

from core.design_rules import LayoutRules
from core.theme import NativeTheme

T = TypeVar("T")


class CompositionLocal(Generic[T]):
    """A dynamically scoped value with a factory-provided default."""

    def __init__(self, default_factory: Callable[[], T]) -> None:
        if not callable(default_factory):
            raise TypeError("default_factory must be callable")
        self._default = default_factory()
        self._value: ContextVar[T] = ContextVar(
            f"yuktara_ui_composition_local_{id(self)}", default=self._default
        )

    @property
    def current(self) -> T:
        return self._value.get()

    @contextmanager
    def provides(self, value: T) -> Iterator[T]:
        token = self._value.set(value)
        try:
            yield value
        finally:
            self._value.reset(token)


@contextmanager
def CompositionLocalProvider(*providers: object) -> Iterator[None]:
    """Enter several local providers, or a mapping of locals to values."""
    with ExitStack() as stack:
        for provider in providers:
            if isinstance(provider, Mapping):
                for local, value in provider.items():
                    if not isinstance(local, CompositionLocal):
                        raise TypeError("provider mappings must use CompositionLocal keys")
                    stack.enter_context(local.provides(value))
            else:
                stack.enter_context(provider)  # type: ignore[arg-type]
        yield


LocalTheme: CompositionLocal[NativeTheme] = CompositionLocal(NativeTheme)
LocalRules: CompositionLocal[LayoutRules] = CompositionLocal(LayoutRules)
LocalOverlayManager: CompositionLocal[Any] = CompositionLocal(lambda: None)