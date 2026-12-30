"""Play the supplied MP3 and MP4 from Yuktara's media API."""
from yuktara.ui import Arrangement
from yuktara.theme import dp
from pathlib import Path
import sys

from compose.application import run_app
from compose.media import MediaPlayer
from yuktara.ui import Button, Column, Modifier, Text

ROOT = Path(__file__).resolve().parent
AUDIO = ROOT / "assets" / "music.mp3"
VIDEO = ROOT / "assets" / "music-video.mp4"
WEB = sys.platform == "emscripten"
players = {}


def screen():
    audio_source = "media/music.mp3" if WEB else AUDIO
    video_source = "media/music-video.mp4" if WEB else VIDEO
    audio = MediaPlayer(audio_source, audio_only=True)
    video = MediaPlayer(video_source, inline=True)
    players.update(audio=audio, video=video)

    if WEB:
        from js import document
        main = document.querySelector("main")
        for item, label, bottom in (
            (video, "Aaj Unse Milna Hai — video", "70px"),
            (audio, "Romantic Hindi songs — audio", "16px"),
        ):
            element = item._engine.element
            element.setAttribute("aria-label", label)
            element.style.cssText = (
                f"position:fixed;z-index:4;left:50%;bottom:{bottom};"
                "transform:translateX(-50%);width:min(760px,92vw);"
                "filter:drop-shadow(0 8px 18px #0004)"
            )
            if item is video:
                element.style.height = "min(48vh,430px)"
            main.appendChild(element)
        return Column(
            Text("Yuktara Media Player", role="title"),
            Text("Use the audio and video controls below."),
            verticalArrangement=Arrangement.spacedBy("16dp"), modifier=Modifier().padding(dp(24)),
        )

    return Column(
        Text("Yuktara Media Player", role="title"),
        Text("Audio — " + AUDIO.name),
        Button(audio.play, "Play audio"),
        Button(audio.pause, "Pause audio"),
        Text("Video — " + VIDEO.name),
        Button(video.play, "Play video"),
        Button(video.pause, "Pause video"),
        verticalArrangement=Arrangement.spacedBy("12dp"), modifier=Modifier().padding(dp(24)),
    )


if __name__ == "__main__":
    run_app(screen, title="Yuktara Media Player", width=720, height=520)
