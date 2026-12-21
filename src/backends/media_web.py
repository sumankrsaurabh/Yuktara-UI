"""Browser decoding and CanvasKit presentation without a JavaScript player."""
from math import isfinite


class BrowserMedia:
    name = "Browser media"

    def __init__(self,audio_only):
        from js import document
        self.element = document.createElement("audio" if audio_only else "video")
        self.element.playsInline = True
        self.element.preload = "metadata"
        self.element.controls = True
        if not audio_only:
            self.element.crossOrigin = "anonymous"
        self.audio_only = audio_only
        self.request = 0
        self.error = None
        self.state = "idle"

    @property
    def video(self):
        return bool(getattr(self.element,"videoWidth",0))

    @property
    def audio(self):
        if self.audio_only:
            return self.element.readyState > 0
        return getattr(self.element,"webkitAudioDecodedByteCount",0)>0 or None

    def can_play_type(self,mime):
        return self.element.canPlayType(mime) or "unsupported"

    def load(self,source):
        self.request += 1
        self.error = None
        self.state = "ready"
        if source.startswith("media/"):
            source = "./" + source
        self.element.src = source
        self.element.load()

    def play(self):
        from pyodide.ffi import create_once_callable
        self.request += 1
        generation = self.request
        self.state = "opening"
        self.error = None

        def rejected(reason):
            if generation == self.request:
                self.error = str(reason)

        self.element.play().catch(create_once_callable(rejected))

    def pause(self):
        self.request += 1
        self.element.pause()
        self.state = "paused"

    def stop(self):
        self.pause()
        self.element.currentTime = 0
        self.state = "stopped"

    def seek(self,seconds):
        self.element.currentTime = seconds

    def set_muted(self,value):
        self.element.muted = value

    def set_volume(self,value):
        self.element.volume = value

    def set_loop(self,value):
        self.element.loop = value

    def set_rate(self,value):
        self.element.defaultPlaybackRate = self.element.playbackRate = value

    def snapshot(self):
        el = self.element
        error = self.error
        if el.error:
            error = el.error.message or f"Media error {el.error.code}"
        if error:
            state = "error"
        elif el.ended:
            state = "ended"
        elif el.paused:
            state = self.state
        else:
            state = "playing" if el.readyState >= 3 else "buffering"
        return state,el.currentTime,el.duration if isfinite(el.duration) else None,bool(el.seekable.length),error

    def _tracks(self,kind):
        return getattr(self.element,"audioTracks" if kind=="audio" else "textTracks",())

    def tracks(self,kind):
        return [(index,item.label or item.language or str(index)) for index,item in enumerate(self._tracks(kind))]

    def select_track(self,kind,track_id):
        for index,item in enumerate(self._tracks(kind)):
            if kind=="audio":
                item.enabled = index==track_id
            else:
                item.mode = "showing" if index==track_id else "disabled"

    def draw(self,renderer,bounds):
        el = self.element
        if el.readyState<2 or not self.video:
            return
        w,h = el.videoWidth,el.videoHeight
        scale = min(bounds.width/w,bounds.height/h)
        rect = renderer.kit.XYWHRect
        image = renderer.kit.MakeImageFromCanvasImageSource(el)
        try:
            dest = rect(bounds.x+(bounds.width-w*scale)/2,bounds.y+(bounds.height-h*scale)/2,w*scale,h*scale)
            renderer.canvas.drawImageRect(image,rect(0,0,w,h),dest,renderer.brush(0xffffffff))
        finally:
            image.delete()

    def close(self):
        self.pause()
        self.element.removeAttribute("src")
        self.element.load()
