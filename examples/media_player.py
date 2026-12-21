"""Play the supplied MP3 and MP4 from Yuktara's media API."""
from pathlib import Path
import sys

from compose.application import run_app
from compose.media import MediaPlayer
from components import Button, Label, Text, column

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
        return column(
            Label("Yuktara Media Player"),
            Text("Use the audio and video controls below."),
            spacing=16, padding=24,
        )

    return column(
        Label("Yuktara Media Player"),
        Text("Audio — " + AUDIO.name),
        Button("Play audio", on_click=lambda _event: audio.play()),
        Button("Pause audio", on_click=lambda _event: audio.pause()),
        Text("Video — " + VIDEO.name),
        Button("Play video", on_click=lambda _event: video.play()),
        Button("Pause video", on_click=lambda _event: video.pause()),
        spacing=12, padding=24,
    )


if __name__ == "__main__":
    run_app(screen, title="Yuktara Media Player", width=720, height=520)
