"""Small dependency-free WAV and MJPEG-AVI reader for every desktop OS."""
from contextlib import contextmanager
from pathlib import Path
import struct
import wave


@contextmanager
def open_file(source, audio_only=False):
    path = Path(source)
    if path.suffix.lower() == ".wav":
        with wave.open(str(path), "rb") as reader:
            channels, rate, width = reader.getnchannels(), reader.getframerate(), reader.getsampwidth()
            if width != 2:
                raise OSError("WAV playback currently requires 16-bit PCM")
            yield Wav(reader, (rate, channels), reader.getnframes()/rate)
        return
    yield Avi(path)


class Wav:
    video = None
    def __init__(self,reader,audio,duration): self.reader,self.audio,self.duration=reader,audio,duration
    def seek(self,seconds): self.reader.setpos(min(self.reader.getnframes(),int(seconds*self.audio[0])))
    def read(self):
        data=self.reader.readframes(4096)
        return False,(self.reader.tell()/self.audio[0] if data else None),data


class Avi:
    audio = None
    video = None
    def __init__(self,path):
        from PIL import Image
        self.image=Image.open(path)
        if self.image.format!="MPEG":
            raise OSError("Expected MJPEG AVI")
        self.duration=float(self.image.n_frames)/float(self.image.info.get("fps",24))
        self.video=(self.image.width,self.image.height,0)
        self.fps=float(self.image.info.get("fps",24))
    def seek(self,seconds): self.image.seek(min(self.image.n_frames-1,int(seconds*self.fps)))
    def read(self):
        try:
            stamp=self.image.tell()/self.fps
            self.image.seek(self.image.tell()+1)
            return True,stamp,self.image.convert("RGB").tobytes()
        except EOFError:
            return True,None,None
