"""Audio and video playback in seconds with a shared desktop/browser API."""
from __future__ import annotations

from dataclasses import dataclass
from math import isfinite
from os import fspath
from collections import deque
from pathlib import Path


@dataclass(frozen=True)
class Playback:
    state: str
    position: float
    duration: float | None
    seekable: bool
    error: str | None = None

    @property
    def playing(self):
        return self.state in {"opening", "playing", "buffering"}


def _number(value, name, minimum, maximum=float("inf")):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
        raise ValueError(f"{name} must be a finite number")
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return float(value)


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
        self._engine = engine
        self.inline = inline
        self.audio_only = audio_only
        self.source = None
        self.closed = False
        self.playlist = deque()
        self._listeners = set()
        self._last_status = None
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

    def _check(self, loaded=False):
        if self.closed:
            raise RuntimeError("Player is closed")
        if loaded and self.source is None:
            raise RuntimeError("Load media before playback")

    @property
    def backend(self):
        return self._engine.name

    def can_play_type(self, mime_type):
        """Return 'probably', 'maybe', 'unsupported' or 'unknown' for a MIME/codec string."""
        self._check()
        return self._engine.can_play_type(mime_type)

    def load(self, source):
        self._check()
        source = fspath(source)
        if not isinstance(source, str) or not source.strip() or "\0" in source:
            raise ValueError("Expected a nonempty path or media URL")
        self._engine.load(source)
        self.source = source
        return self

    def play(self, source=None):
        if source is not None:
            self.load(source)
        self._check(True)
        self._engine.play()
        self._notify()
        return self

    def pause(self):
        self._check(True)
        self._engine.pause()
        self._notify()

    def toggle(self):
        if self.status.playing:
            self.pause()
        else:
            self.play()

    def stop(self):
        self._check(True)
        self._engine.stop()
        self._notify()

    def subscribe(self, callback):
        """Observe immutable playback snapshots. Returns an unsubscribe function."""
        self._check()
        if not callable(callback):
            raise TypeError("callback must be callable")
        self._listeners.add(callback)
        callback(self.status)
        def unsubscribe():
            self._listeners.discard(callback)
        return unsubscribe

    def _notify(self):
        status = self.status
        if status != self._last_status:
            self._last_status = status
            for callback in tuple(self._listeners):
                callback(status)

    def add(self, *sources):
        """Append media paths or URLs to the playback queue."""
        self._check()
        for source in sources:
            value = fspath(source)
            if not isinstance(value, str) or not value.strip() or "\0" in value:
                raise ValueError("Expected nonempty media paths or URLs")
            self.playlist.append(value)
        return self

    def next(self):
        self._check()
        if not self.playlist:
            self.stop()
            return None
        source = self.playlist.popleft()
        self.load(source)
        self.play()
        return source

    def previous(self):
        self._check(True)
        if self.position > 3:
            self.seek(0)
        else:
            self.playlist.appendleft(self.source)
            self.next()

    def seek(self, seconds):
        self._check(True)
        seconds = _number(seconds, "position", 0)
        info = self.status
        if not info.seekable:
            raise RuntimeError("This source is not seekable yet")
        self._engine.seek(seconds if info.duration is None else min(seconds, info.duration))

    def skip(self, seconds):
        self.seek(max(0, self.position + _number(seconds, "offset", -float("inf"))))

    @property
    def status(self):
        if self.closed:
            return Playback("closed", 0, None, False)
        if self.source is None:
            return Playback("idle", 0, None, False)
        return Playback(*self._engine.snapshot())

    @property
    def position(self):
        return self.status.position

    @property
    def duration(self):
        return self.status.duration

    @property
    def playing(self):
        return self.status.playing

    @property
    def volume(self):
        return self._volume

    @volume.setter
    def volume(self, value):
        self._check()
        value = _number(value, "volume", 0, 1)
        self._engine.set_volume(value)
        self._volume = value

    @property
    def muted(self):
        return self._muted

    @muted.setter
    def muted(self, value):
        self._check()
        self._engine.set_muted(bool(value))
        self._muted = bool(value)

    @property
    def loop(self):
        return self._loop

    @loop.setter
    def loop(self, value):
        self._check()
        self._engine.set_loop(bool(value))
        self._loop = bool(value)

    @property
    def rate(self):
        return self._rate

    @rate.setter
    def rate(self, value):
        self._check()
        value = _number(value, "rate", 0.25, 4.0)
        self._engine.set_rate(value)
        self._rate = value

    def tracks(self, kind="audio"):
        self._check(True)
        if kind not in ("audio", "subtitle"):
            raise ValueError("Expected audio or subtitle")
        return self._engine.tracks(kind)

    def select_track(self, kind, track_id):
        if track_id not in dict(self.tracks(kind)):
            raise ValueError("Track is not available")
        self._engine.select_track(kind, track_id)

    def draw(self, renderer, bounds):
        if not self.closed and self.source and self.inline and not self.audio_only:
            self._engine.draw(renderer, bounds)

    def close(self):
        if not self.closed:
            self.closed = True
            self._engine.close()
            self._listeners.clear()
            self.playlist.clear()

    def __enter__(self):
        self._check()
        return self

    def __exit__(self, *_):
        self.close()
