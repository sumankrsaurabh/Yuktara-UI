"""Select a platform decoder while sharing the desktop clock and presentation."""
from __future__ import annotations

import sys
from pathlib import Path
from threading import Event, RLock, Thread
from time import monotonic
from urllib.parse import urlsplit


def create_engine(*, inline, audio_only):
    if sys.platform == "emscripten":
        from .media_web import BrowserMedia
        return BrowserMedia(audio_only)
    return DesktopMedia(audio_only)


def reader_for(source):
    suffix = Path(urlsplit(source).path).suffix.lower()
    if suffix in (".wav",".avi") and "://" not in source:
        from .media_portable import open_file
        return open_file
    if sys.platform == "win32":
        from .media_foundation import open_reader
    elif sys.platform == "darwin":
        from .media_apple import open_reader
    elif sys.platform.startswith("linux"):
        from .media_linux import open_reader
    else:
        raise OSError("This desktop supports local WAV and MJPEG AVI files")
    return open_reader


class DesktopMedia:
    name = "Yuktara Desktop"

    def __init__(self,audio_only):
        self.audio_only = audio_only
        self._lock = RLock()
        self.worker = None
        self.source = None
        self.duration = self.error = self.frame = None
        self.audio = self.video = None
        self.state = "idle"
        self.position = 0
        self.paused = False
        self.target = None
        self.volume = self.rate = 1
        self.muted = self.loop = False

    def can_play_type(self,mime):
        return "maybe" if mime.split(";")[0].lower() in ("audio/wav","video/x-msvideo") else "unknown"

    def load(self,source):
        if "://" not in source:
            source = str(Path(source).expanduser().resolve(strict=True))
        self.stop()
        self.source = source
        self.state = "ready"
        self.duration = self.error = self.audio = self.video = None

    def play(self):
        if self.state == "paused":
            self.paused = False
            self.state = "playing"
            return
        if self.state in ("playing","opening"):
            return
        self.stop()
        self.error = None
        self.state = "opening"
        self.cancel = Event()
        self.worker = Thread(target=self._decode,args=(self.cancel,),daemon=True,name="Yuktara media")
        self.worker.start()

    def pause(self):
        if self.state in ("opening","playing"):
            self.paused = True
            self.state = "paused"

    def stop(self):
        if self.worker:
            self.cancel.set()
            self.worker.join(timeout=2)
            if self.worker.is_alive():
                raise RuntimeError("Decoder is still closing")
            self.worker = None
        self.state = "stopped"
        self.position = 0
        self.error = self.target = self.frame = None
        self.paused = False

    close = stop

    def set_loop(self,value):
        self.loop = value

    def set_muted(self,value):
        self.muted = value

    def set_volume(self,value):
        self.volume = value

    def set_rate(self,value):
        self.rate = value

    def tracks(self,kind):
        return [(0,"Default audio")] if kind=="audio" and self.audio else []

    def select_track(self,kind,track_id):
        if kind!="audio" or track_id!=0:
            raise ValueError("Only the primary audio track is decoded")

    def seek(self,seconds):
        with self._lock:
            self.target = seconds

    def snapshot(self):
        seekable = self.duration is not None and self.state in ("playing","paused")
        return self.state,self.position,self.duration,seekable,self.error

    def _decode(self,cancel):
        from .media_audio import Output
        sink = None
        try:
            with reader_for(self.source)(self.source,self.audio_only) as reader:
                self.duration = reader.duration
                self.audio,self.video = reader.audio,reader.video
                if self.audio:
                    sink = Output(*self.audio)
                self.state = "paused" if self.paused else "playing"
                settings = None
                expected = {k for k,v in enumerate((self.audio,self.video)) if v}
                pending = None
                ended = set()
                last = monotonic()
                start = 0
                while not cancel.is_set():
                    now = monotonic()
                    if not self.paused:
                        self.position += (now-last)*self.rate
                        if self.duration:
                            self.position = min(self.position,self.duration)
                    last = now
                    with self._lock:
                        seek,self.target = self.target,None
                    if seek is not None:
                        reader.seek(seek)
                        if sink:
                            sink.verify(sink.clear(sink.stream))
                        self.position = start = seek
                        last = monotonic()
                        ended.clear()
                        pending = None
                    config = (0 if self.muted else self.volume,self.rate,self.paused)
                    if sink and config!=settings:
                        sink.configure(*config)
                        settings = config
                    if self.paused:
                        cancel.wait(.02)
                        continue
                    if ended == expected:
                        if ((sink and sink.queued(sink.stream)>0)
                                or (self.duration and self.position < self.duration)):
                            cancel.wait(.01)
                            continue
                        if self.loop:
                            self.target = 0
                            continue
                        self.state = "ended"
                        return
                    if pending is None:
                        video,stamp,data = reader.read()
                        if stamp is None:
                            ended.add(video)
                            continue
                        if not data or stamp+.001 < start:
                            continue
                        pending = video,stamp,data
                    video,stamp,data = pending
                    delay = (stamp-self.position)/self.rate - (0 if video else .08)
                    if delay > .001:
                        cancel.wait(min(.01,delay))
                        continue
                    if video:
                        self.frame = reader.video,data
                    elif sink:
                        sink.write(data)
                    pending = None
        except Exception as exc:
            self.error = str(exc) or type(exc).__name__
            self.state = "error"
        finally:
            if sink:
                sink.close()

    def draw(self,renderer,bounds):
        frame = self.frame
        if frame is None:
            return
        (w,h,stride),pixels = frame
        if stride == 0:
            image = renderer._module().Image.MakeFromEncoded(pixels)
        else:
            if len(pixels)<abs(stride)*h or abs(stride)<w*4:
                return
            kit = renderer._module()
            info = kit.ImageInfo.Make(w,h,kit.ColorType.kBGRA_8888_ColorType,kit.AlphaType.kOpaque_AlphaType)
            image = kit.Image.MakeRasterCopy(kit.Pixmap(info,pixels,abs(stride)))
        if image is None:
            return
        renderer.save()
        try:
            if stride < 0:
                renderer.canvas.translate(0,2*bounds.y+bounds.height)
                renderer.canvas.scale(1,-1)
            renderer.draw_image(image,bounds.x,bounds.y,bounds.width,bounds.height)
        finally:
            renderer.restore()
