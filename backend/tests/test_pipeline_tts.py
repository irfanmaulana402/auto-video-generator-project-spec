import tempfile
from pathlib import Path
from app.pipeline.tts import get_voice_for_language, generate_voiceover, _generate_synthetic_fallback_audio


def test_get_voice_for_language():
    assert get_voice_for_language("id") == "id-ID-GadisNeural"
    assert get_voice_for_language("id-ID") == "id-ID-GadisNeural"
    assert get_voice_for_language("en") == "en-US-JennyNeural"
    assert get_voice_for_language("es") == "es-ES-ElviraNeural"


def test_synthetic_fallback_audio():
    with tempfile.TemporaryDirectory() as td:
        out_file = str(Path(td) / "synth.mp3")
        dur = _generate_synthetic_fallback_audio("Tes satu dua tiga narasi suara sintetis.", out_file)
        assert Path(out_file).exists()
        assert dur > 1.0
        assert Path(out_file).stat().st_size > 0


def test_generate_voiceover():
    with tempfile.TemporaryDirectory() as td:
        out_file = str(Path(td) / "voice.mp3")
        dur = generate_voiceover("Halo, selamat pagi.", language="id", output_path=out_file)
        assert Path(out_file).exists()
        assert dur > 0.5
        assert Path(out_file).stat().st_size > 0
