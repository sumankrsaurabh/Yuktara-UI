"""PCM output through the same native runtime used by Yuktara windows."""
import ctypes as c


class Spec(c.Structure):
    _fields_ = [("format", c.c_int),("channels", c.c_int),("freq", c.c_int)]


class Output:
    def __init__(self, frequency, channels):
        from .manager import ensure_sdl3_runtime
        lib = c.CDLL(ensure_sdl3_runtime())
        ptr = c.c_void_p

        def bind(name, result, *args):
            function = getattr(lib, "SDL_" + name)
            function.argtypes, function.restype = args, result
            return function

        self.error = bind("GetError", c.c_char_p)
        self.quit = bind("QuitSubSystem", None, c.c_uint)
        self.destroy = bind("DestroyAudioStream", None, ptr)
        self.put = bind("PutAudioStreamData", c.c_bool, ptr, ptr, c.c_int)
        self.gain = bind("SetAudioStreamGain", c.c_bool, ptr,c.c_float)
        self.speed = bind("SetAudioStreamFrequencyRatio", c.c_bool,ptr,c.c_float)
        self.resume = bind("ResumeAudioStreamDevice",c.c_bool,ptr)
        self.pause = bind("PauseAudioStreamDevice",c.c_bool,ptr)
        self.clear = bind("ClearAudioStream",c.c_bool,ptr)
        self.queued = bind("GetAudioStreamQueued",c.c_int,ptr)
        self.verify(bind("InitSubSystem",c.c_bool,c.c_uint)(0x10))
        spec = Spec(0x8010,channels,frequency)
        self.stream = bind("OpenAudioDeviceStream",ptr,c.c_uint,ptr,ptr,ptr)(
            0xffffffff,c.byref(spec),None,None)
        if not self.stream:
            self.quit(0x10)
            self.verify(False)

    def verify(self,ok):
        if not ok:
            raise OSError(self.error().decode(errors="replace"))

    def configure(self,gain,rate,paused):
        self.verify(self.gain(self.stream,gain))
        self.verify(self.speed(self.stream,rate))
        self.verify((self.pause if paused else self.resume)(self.stream))

    def write(self,data):
        self.verify(self.put(self.stream,data,len(data)))

    def close(self):
        self.destroy(self.stream)
        self.quit(0x10)
