import pytest
from app.pipeline.script import generate_script, _generate_fallback_script


def test_generate_script_fallback_indonesian():
    scenes = generate_script(
        topic="5 Tips Coding Bersih",
        style="edukasi",
        language="id",
        duration_sec=30,
    )
    assert len(scenes) == 3
    assert scenes[0]["order"] == 1
    assert "Tahukah kamu" in scenes[0]["narration"]
    assert "visual_query" in scenes[0]
    assert scenes[-1]["order"] == 3
    assert "Itulah pembahasan" in scenes[-1]["narration"]


def test_generate_script_fallback_english():
    scenes = generate_script(
        topic="Morning Habits",
        style="motivation",
        language="en",
        duration_sec=60,
    )
    assert len(scenes) == 6
    assert scenes[0]["order"] == 1
    assert "Have you ever thought" in scenes[0]["narration"]
    assert scenes[-1]["order"] == 6


def test_generate_script_scene_count_bounds():
    # Very short duration -> min 3 scenes
    short_scenes = generate_script("Topik Singkat", duration_sec=10)
    assert len(short_scenes) >= 3

    # Long duration -> max 8 scenes
    long_scenes = generate_script("Topik Panjang", duration_sec=300)
    assert len(long_scenes) <= 8
