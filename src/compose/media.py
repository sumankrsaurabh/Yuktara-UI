"""Audio and video playback in seconds with a shared desktop/browser API."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from math import isfinite
from os import fspath
from threading import RLock

MAX_SOURCE_LENGTH = 4096
MAX_QUEUE_LENGTH = 1024


@dataclass(frozen=True)
class Playback:
    state: str
    position: float
    duration: float | None
    seekable: bool
    error: str | None = None

    @property
    def playing(self) -> bool:
        return self.state in {"opening", "playing", "buffering"}


def _number(value, name: str, minimum: float, maximum: float = float("inf")) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return float(value)


def _validate_source(source) -> str:
    value = fspath(source)
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise ValueError("Expected a nonempty path or media URL")
    if len(value) > MAX_SOURCE_LENGTH:
        raise ValueError(f"Media source exceeds maximum length of {MAX_SOURCE_LENGTH}")
    return value


def _raise_if_errors(message: str, errors: list[Exception]) -> None:
    if not errors:
        return
    if len(errors) == 1:
        raise errors[0]
    raise ExceptionGroup(message, errors)


class MediaPlayer:
    """One playback session. Use inline=True for a VideoPlayer widget.

    Keep the session alive across recompositions and close it when its owner exits.
    Browser play requests may be denied asynchronously. Check status.error.
    """

    def __init__(self, source=None, *, inline=False, audio_only=False, loop=False,
                 volume=1.0, muted=False, rate=1.0, engine=None):
        if engine is None:
            from backends.media import create_engine
            engine = create_engine(inline=inline, audio_only=audio_only)
        self._lock = RLock()
        self._engine = engine
        self.inline = bool(inline)
        self.audio_only = bool(audio_only)
        self.source: str | None = None
        self.closed = False
        self.playlist: deque[str] = deque()
        self._history: deque[str] = deque(maxlen=MAX_QUEUE_LENGTH)
        self._listeners: set = set()
        self._last_status: Playback | None = None
        try:
            self.volume = volume
            self.muted = muted
            self.rate = rate
            self.loop = loop
            if source is not None:
                self.load(source)
        except Exception:
            self.close()
            raise

    def _check(self, loaded: bool = False) -> None:
        if self.closed:
            raise RuntimeError("Player is closed")
        if loaded and self.source is None:
            raise RuntimeError("Load media before playback")

    @property
    def backend(self) -> str:
        return self._engine.name

    def can_play_type(self, mime_type: str) -> str:
        """Return 'probably', 'maybe', 'unsupported' or 'unknown' for a MIME/codec string."""
        with self._lock:
            self._check()
            return self._engine.can_play_type(mime_type)

    def load(self, source):
        value = _validate_source(source)
        with self._lock:
            self._check()
            self._engine.load(value)
            self.source = value
        self._notify()
        return self

    def play(self, source=None):
        if source is not None:
            self.load(source)
        with self._lock:
            self._check(True)
            self._engine.play()
        self._notify()
        return self

    def pause(self):
        with self._lock:
            self._check(True)
            self._engine.pause()
        self._notify()

    def toggle(self):
        if self.status.playing:
            self.pause()
        else:
            self.play()

    def stop(self):
        with self._lock:
            self._check(True)
            self._engine.stop()
        self._notify()

    def subscribe(self, callback):
        """Observe immutable playback snapshots. Returns an unsubscribe function."""
        if not callable(callback):
            raise TypeError("callback must be callable")
        with self._lock:
            self._check()
            self._listeners.add(callback)
            initial = self.status
        callback(initial)

        def unsubscribe():
            with self._lock:
                self._listeners.discard(callback)

        return unsubscribe

    def _notify(self) -> None:
        with self._lock:
            status = self.status
            if status == self._last_status:
                return
            self._last_status = status
            listeners = tuple(self._listeners)
        errors: list[Exception] = []
        for callback in listeners:
            try:
                callback(status)
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred in media playback listeners", errors)

    def add(self, *sources):
        """Append media paths or URLs to the playback queue."""
        validated = [_validate_source(source) for source in sources]
        with self._lock:
            self._check()
            if len(self.playlist) + len(validated) > MAX_QUEUE_LENGTH:
                raise RuntimeError(f"Playback queue limit ({MAX_QUEUE_LENGTH}) reached")
            self.playlist.extend(validated)
        return self

    def next(self) -> str | None:
        with self._lock:
            self._check()
            if not self.playlist:
                has_source = self.source is not None
                if has_source:
                    self._engine.stop()
            else:
                if self.source is not None:
                    self._history.append(self.source)
                next_source = self.playlist.popleft()
                self._engine.load(next_source)
                self.source = next_source
                self._engine.play()
                self._notify()
                return next_source
        if has_source:
            self._notify()
        return None

    def previous(self) -> str | None:
        with self._lock:
            self._check(True)
            if self.position > 3 or not self._history:
                if self.status.seekable:
                    self._engine.seek(0)
                    target = self.source
                else:
                    return self.source
            else:
                prev_source = self._history.pop()
                if self.source is not None:
                    self.playlist.appendleft(self.source)
                self._engine.load(prev_source)
                self.source = prev_source
                self._engine.play()
                target = prev_source
        self._notify()
        return target

    def seek(self, seconds: float):
        seconds = _number(seconds, "position", 0)
        with self._lock:
            self._check(True)
            info = self.status
            if not info.seekable:
                raise RuntimeError("This source is not seekable yet")
            self._engine.seek(seconds if info.duration is None else min(seconds, info.duration))
        self._notify()

    def skip(self, seconds: float):
        self.seek(max(0.0, self.position + _number(seconds, "offset", -float("inf"))))

    @property
    def status(self) -> Playback:
        with self._lock:
            if self.closed:
                return Playback("closed", 0.0, None, False)
            if self.source is None:
                return Playback("idle", 0.0, None, False)
            return Playback(*self._engine.snapshot())

    @property
    def position(self) -> float:
        return self.status.position

    @property
    def duration(self) -> float | None:
        return self.status.duration

    @property
    def playing(self) -> bool:
        return self.status.playing

    @property
    def volume(self) -> float:
        return self._volume

    @volume.setter
    def volume(self, value: float) -> None:
        value = _number(value, "volume", 0, 1)
        with self._lock:
            self._check()
            self._engine.set_volume(value)
            self._volume = value

    @property
    def muted(self) -> bool:
        return self._muted

    @muted.setter
    def muted(self, value: bool) -> None:
        flag = bool(value)
        with self._lock:
            self._check()
            self._engine.set_muted(flag)
            self._muted = flag

    @property
    def loop(self) -> bool:
        return self._loop

    @loop.setter
    def loop(self, value: bool) -> None:
        flag = bool(value)
        with self._lock:
            self._check()
            self._engine.set_loop(flag)
            self._loop = flag

    @property
    def rate(self) -> float:
        return self._rate

    @rate.setter
    def rate(self, value: float) -> None:
        value = _number(value, "rate", 0.25, 4.0)
        with self._lock:
            self._check()
            self._engine.set_rate(value)
            self._rate = value

    def tracks(self, kind: str = "audio"):
        with self._lock:
            self._check(True)
            if kind not in ("audio", "subtitle"):
                raise ValueError("Expected audio or subtitle")
            return self._engine.tracks(kind)

    def select_track(self, kind: str, track_id):
        with self._lock:
            if track_id not in dict(self.tracks(kind)):
                raise ValueError("Track is not available")
            self._engine.select_track(kind, track_id)

    def draw(self, renderer, bounds):
        with self._lock:
            if not self.closed and self.source and self.inline and not self.audio_only:
                self._engine.draw(renderer, bounds)

    def close(self) -> None:
        with self._lock:
            if self.closed:
                return
            self.closed = True
            self._engine.close()
            self.playlist.clear()
            self._history.clear()
            listeners = tuple(self._listeners)
            self._listeners.clear()
            closed_status = Playback("closed", 0.0, None, False)
            self._last_status = closed_status
        errors: list[Exception] = []
        for callback in listeners:
            try:
                callback(closed_status)
            except Exception as exc:
                errors.append(exc)
        _raise_if_errors("errors occurred while closing media playback listeners", errors)

    def __enter__(self):
        with self._lock:
            self._check()
            return self

    def __exit__(self, *_):
        self.close()