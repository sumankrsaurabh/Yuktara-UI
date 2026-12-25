"""Tree-scoped values used while composing native UI nodes."""
from __future__ import annotations

from collections.abc import Callable, Iterator, Mapping
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from types import MappingProxyType
from typing import Any, Generic, TypeVar

from core.design_rules import LayoutRules
from core.theme import NativeTheme
from .lifecycle import ViewModelStoreOwner
from .saved_state import SavedStateHandle

T = TypeVar("T")

_EMPTY_LOCALS: Mapping[CompositionLocal[Any], Any] = MappingProxyType({})
_provided: ContextVar[Mapping[CompositionLocal[Any], Any]] = ContextVar(
    "yuktara_provided_locals", default=_EMPTY_LOCALS
)


class CompositionLocal(Generic[T]):
    """A dynamically scoped value with a factory-provided default."""

    def __init__(
        self,
        default_factory: Callable[[], T],
        *,
        name: str | None = None,
    ) -> None:
        if not callable(default_factory):
            raise TypeError("default_factory must be callable")
        if name is not None and (not isinstance(name, str) or not name.strip() or "\x00" in name):
            raise ValueError("composition local name must be a non-empty string without null bytes")
        self._name = name or f"CompositionLocal_{id(self)}"
        self._default = default_factory()
        self._value: ContextVar[T] = ContextVar(
            f"yuktara_ui_composition_local_{self._name}_{id(self)}",
            default=self._default,
        )

    @property
    def name(self) -> str:
        return self._name

    @property
    def current(self) -> T:
        return self._value.get()

    @property
    def is_provided(self) -> bool:
        """Return True if this local is explicitly provided in the active scope."""
        return self in _provided.get()

    @contextmanager
    def provides(self, value: T) -> Iterator[T]:
        token = self._value.set(value)
        try:
            updated = dict(_provided.get())
            updated[self] = value
            scope = _provided.set(MappingProxyType(updated))
        except Exception:
            self._value.reset(token)
            raise
        try:
            yield value
        finally:
            _provided.reset(scope)
            self._value.reset(token)

    def __repr__(self) -> str:
        return f"CompositionLocal(name={self._name!r})"


def capture_locals() -> Mapping[CompositionLocal[Any], Any]:
    """Return an immutable snapshot of explicit providers in the active scope."""
    return MappingProxyType(dict(_provided.get()))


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
            elif callable(getattr(provider, "__enter__", None)) and callable(
                getattr(provider, "__exit__", None)
            ):
                stack.enter_context(provider)  # type: ignore[arg-type]
            else:
                raise TypeError(
                    "providers must be CompositionLocal mappings or context managers"
                )
        yield


LocalTheme: CompositionLocal[NativeTheme] = CompositionLocal(NativeTheme, name="LocalTheme")
LocalRules: CompositionLocal[LayoutRules] = CompositionLocal(LayoutRules, name="LocalRules")
LocalWindow: CompositionLocal[Any | None] = CompositionLocal(lambda: None, name="LocalWindow")
LocalOverlayManager: CompositionLocal[Any] = CompositionLocal(lambda: None, name="LocalOverlayManager")
LocalViewModelStoreOwner: CompositionLocal[ViewModelStoreOwner | None] = CompositionLocal(
    lambda: None, name="LocalViewModelStoreOwner"
)
LocalSavedStateHandle: CompositionLocal[SavedStateHandle | None] = CompositionLocal(
    lambda: None, name="LocalSavedStateHandle"
)
LocalNavController: CompositionLocal[Any | None] = CompositionLocal(
    lambda: None, name="LocalNavController"
)

__all__ = [
    "CompositionLocal",
    "CompositionLocalProvider",
    "LocalNavController",
    "LocalOverlayManager",
    "LocalRules",
    "LocalSavedStateHandle",
    "LocalTheme",
    "LocalViewModelStoreOwner",
    "LocalWindow",
    "capture_locals",
]