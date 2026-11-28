import tempfile
from pathlib import Path
from app.pipeline.subtitle import format_srt_timestamp, generate_subtitles


def test_format_srt_timestamp():
    assert format_srt_timestamp(0.0) == "00:00:00,000"
    assert format_srt_timestamp(65.5) == "00:01:05,500"
    assert format_srt_timestamp(3661.123) == "01:01:01,123"


def test_generate_subtitles():
    with tempfile.TemporaryDirectory() as td:
        out_srt = str(Path(td) / "test.srt")
        scenes = [
            {"order": 1, "narration": "Kalimat pertama narasi video.", "duration_sec": 3.0},
            {"order": 2, "narration": "Kalimat kedua yang sangat penting untuk diperhatikan pemirsa.", "duration_sec": 4.5},
        ]
        res = generate_subtitles(scenes, out_srt)
        assert res == out_srt
        assert Path(out_srt).exists()

        content = Path(out_srt).read_text(encoding="utf-8")
        assert "00:00:00,000 -->" in content
        assert "Kalimat pertama narasi video." in content
