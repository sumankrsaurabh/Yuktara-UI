"""Windows Media Foundation source reader. All COM calls run on the decoder thread."""
import ctypes as c
from contextlib import contextmanager
from uuid import UUID

P = c.c_void_p
U = c.c_uint32
AUDIO, VIDEO, ANY = 0xfffffffd, 0xfffffffc, 0xfffffffe


def guid(value):
    return (c.c_byte * 16).from_buffer_copy(UUID(value).bytes_le)


MAJOR = guid("48eba18e-f8c9-4687-bf11-0a74c9f96a8f")
SUBTYPE = guid("f7e34c9a-42e8-4714-b74b-cb29d72c35e5")
SOUND = guid("73647561-0000-0010-8000-00aa00389b71")
PICTURE = guid("73646976-0000-0010-8000-00aa00389b71")
PCM = guid("00000001-0000-0010-8000-00aa00389b71")
RGB32 = guid("00000016-0000-0010-8000-00aa00389b71")
PROCESS = guid("0f81da2c-b537-4672-a8b2-a681b17307a3")
SIZE = guid("1652c33d-d6b2-4012-b834-72030849a37d")
STRIDE = guid("644b4e48-1e02-4516-b0eb-c01ca9d49ac6")
BITS = guid("f2deb57f-40fa-4764-aa33-ed4f2d1ff669")
CHANNELS = guid("37e48bf5-645e-4c5b-89de-ada9e29b696a")
HZ = guid("5faeeae7-0290-4c31-9e8a-c534f68d9dba")
DURATION = guid("6c990d33-bb8e-477a-8598-0d5d96fcd88a")


class Variant(c.Structure):
    _fields_ = [("vt",c.c_ushort), ("reserved",c.c_ushort*3), ("value",c.c_longlong), ("pad",P)]


def check(code):
    if code < 0:
        raise OSError(f"Windows media error 0x{code & 0xffffffff:08X}")


def call(obj, slot, *args):
    if not obj:
        raise RuntimeError("Missing media interface")
    address = c.cast(obj, c.POINTER(c.POINTER(P)))[0][slot]
    signature = c.WINFUNCTYPE(c.c_long, P, *(U if isinstance(a,int) else P for a in args))
    check(signature(address)(obj,*args))


@contextmanager
def interface():
    obj = P()
    try:
        yield obj
    finally:
        if obj:
            call(obj,2)


def attribute(obj, key, *, wide=False):
    result = c.c_uint64() if wide else U()
    call(obj,8 if wide else 7,key,c.byref(result))
    return result.value


@contextmanager
def open_reader(source, audio_only):
    ole = c.OleDLL("ole32")
    ole.CoInitializeEx(None,0)
    mf = c.WinDLL("mfplat")
    try:
        check(mf.MFStartup(0x20070,0))
        try:
            with interface() as attrs, interface() as obj:
                check(mf.MFCreateAttributes(c.byref(attrs),1))
                call(attrs,21,PROCESS,1)
                create = c.WinDLL("mfreadwrite").MFCreateSourceReaderFromURL
                check(create(c.c_wchar_p(source),attrs,c.byref(obj)))
                yield Reader(obj,mf,audio_only)
        finally:
            mf.MFShutdown()
    finally:
        ole.CoUninitialize()


class Reader:
    def __init__(self,obj,mf,audio_only):
        self.obj = obj
        self.audio = self.video = self.duration = None
        self.streams = {}
        duration = Variant()
        try:
            call(obj,12,0xffffffff,DURATION,c.byref(duration))
            if duration.vt in (20,21) and duration.value > 0:
                self.duration = duration.value / 10_000_000
        except OSError:
            pass
        finally:
            c.windll.ole32.PropVariantClear(c.byref(duration))

        call(obj,4,ANY,0)  # deselect all before selecting the first playable tracks
        failures = []
        for stream in ([AUDIO] if audio_only else [AUDIO,VIDEO]):
            try:
                with interface() as output:
                    check(mf.MFCreateMediaType(c.byref(output)))
                    call(output,24,MAJOR,SOUND if stream==AUDIO else PICTURE)
                    call(output,24,SUBTYPE,PCM if stream==AUDIO else RGB32)
                    if stream==AUDIO:
                        call(output,21,BITS,16)
                    call(obj,7,stream,None,output)
                    call(obj,4,stream,1)
                    self.describe(stream)
            except OSError as exc:
                failures.append(str(exc))
        if not self.video and not self.audio:
            raise OSError("No playable streams. " + ", ".join(failures))

    def describe(self,stream):
        with interface() as fmt:
            call(self.obj,6,stream,c.byref(fmt))
            kind = (c.c_byte*16)()
            call(fmt,10,MAJOR,kind)
            video = bytes(kind)==bytes(PICTURE)
            if video:
                packed = attribute(fmt,SIZE,wide=True)
                w,h = packed>>32,packed & 0xffffffff
                try:
                    stride = c.c_int32(attribute(fmt,STRIDE)).value
                except OSError:
                    stride = -4*w
                self.video = w,h,stride
            else:
                if attribute(fmt,BITS)!=16:
                    raise OSError("Expected 16-bit audio")
                self.audio = attribute(fmt,HZ),attribute(fmt,CHANNELS)
            self.streams[stream] = video

    def seek(self,seconds):
        value = Variant(vt=20,value=int(seconds*10_000_000))
        call(self.obj,8,(c.c_byte*16)(),c.byref(value))

    def read(self):
        index,flags,stamp = U(),U(),c.c_longlong()
        with interface() as sample:
            call(self.obj,9,ANY,0,c.byref(index),c.byref(flags),c.byref(stamp),c.byref(sample))
            if flags.value & 1:
                raise OSError("Decoder failed")
            if index.value not in self.streams or flags.value & 32:
                self.describe(index.value)
            video = self.streams[index.value]
            if flags.value & 2:
                return video, None, None
            if not sample:
                return video, 0, b""
            with interface() as buffer:
                call(sample,41,c.byref(buffer))
                data,length = P(),U()
                call(buffer,3,c.byref(data),None,c.byref(length))
                try:
                    return video, stamp.value/10_000_000, c.string_at(data,length.value)
                finally:
                    call(buffer,4)
