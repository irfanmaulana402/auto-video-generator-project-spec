import tempfile
from pathlib import Path
from app.pipeline.render import escape_ffmpeg_path, render_video
from app.pipeline.visuals import fetch_visual
from app.pipeline.tts import _generate_synthetic_fallback_audio
from app.pipeline.subtitle import generate_subtitles


def test_escape_ffmpeg_path():
    assert escape_ffmpeg_path("C:\\storage\\file.srt") == "C\\:/storage/file.srt"
    assert escape_ffmpeg_path("/tmp/it's.srt") == "/tmp/it\\'s.srt"


def test_render_video():
    with tempfile.TemporaryDirectory() as td:
        td_p = Path(td)
        clip1 = str(td_p / "clip1.mp4")
        clip2 = str(td_p / "clip2.mp4")
        fetch_visual("Scene 1", "9:16", 1.5, clip1)
        fetch_visual("Scene 2", "9:16", 1.5, clip2)

        audio1 = str(td_p / "audio1.mp3")
        audio2 = str(td_p / "audio2.mp3")
        _generate_synthetic_fallback_audio("Audio 1", audio1)
        _generate_synthetic_fallback_audio("Audio 2", audio2)

        scenes = [
            {"clip_path": clip1, "audio_path": audio1, "narration": "Intro", "duration_sec": 1.5},
            {"clip_path": clip2, "audio_path": audio2, "narration": "Outro", "duration_sec": 1.5},
        ]

        sub_file = str(td_p / "sub.srt")
        generate_subtitles(scenes, sub_file)

        final_out = str(td_p / "final.mp4")
        res = render_video(scenes, sub_file, "9:16", final_out)
        assert res == final_out
        assert Path(final_out).exists()
        assert Path(final_out).stat().st_size > 0
