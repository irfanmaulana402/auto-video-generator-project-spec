import tempfile
from pathlib import Path
from app.pipeline.visuals import get_dimensions, fetch_visual


def test_get_dimensions():
    assert get_dimensions("9:16") == (1080, 1920)
    assert get_dimensions("16:9") == (1920, 1080)
    assert get_dimensions("1:1") == (1080, 1080)
    assert get_dimensions("unknown") == (1080, 1920)


def test_fetch_visual_synthetic():
    with tempfile.TemporaryDirectory() as td:
        out_clip = str(Path(td) / "test_visual.mp4")
        res = fetch_visual(
            visual_query="Pemandangan Alam Indah",
            aspect_ratio="9:16",
            target_duration_sec=2.0,
            output_path=out_clip,
        )
        assert res == out_clip
        assert Path(out_clip).exists()
        assert Path(out_clip).stat().st_size > 0
