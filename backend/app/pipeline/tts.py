import asyncio
import logging
import os
from pathlib import Path
import re
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)

# Default neural voices
VOICE_MAP = {
    "id": "id-ID-GadisNeural",
    "en": "en-US-JennyNeural",
    "es": "es-ES-ElviraNeural",
    "ja": "ja-JP-NanamiNeural",
    "fr": "fr-FR-DeniseNeural",
    "de": "de-DE-KatjaNeural",
}


def get_voice_for_language(language: str) -> str:
    lang_code = language.strip().lower().split("-")[0]
    return VOICE_MAP.get(lang_code, "id-ID-GadisNeural")


def get_media_duration(file_path: str) -> float:
    """Extracts duration in seconds using ffmpeg."""
    try:
        cmd = ["ffmpeg", "-i", str(file_path)]
        result = subprocess.run(cmd, stderr=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        match = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", result.stderr)
        if match:
            h, m, s = match.groups()
            return int(h) * 3600 + int(m) * 60 + float(s)
    except Exception as e:
        logger.warning("Could not read duration for %s: %s", file_path, e)
    return 3.0


async def _synthesize_edge_tts(text: str, voice: str, output_path: str) -> None:
    import edge_tts
    communicate = edge_tts.Communicate(text, voice)
    await communicate.save(output_path)


def _generate_synthetic_fallback_audio(narration: str, output_path: str) -> float:
    """Generates silent audio with realistic duration based on word count."""
    word_count = len(narration.split())
    # Typical speaking rate: ~2.5 words per second
    estimated_duration = max(2.0, round(word_count / 2.5, 2))
    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "anullsrc=r=44100:cl=mono",
        "-t",
        str(estimated_duration),
        "-q:a",
        "9",
        "-acodec",
        "libmp3lame",
        str(output_path),
    ]
    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    return estimated_duration


def generate_voiceover(narration: str, language: str = "id", output_path: str = "") -> float:
    """Generates TTS voiceover and returns the audio duration in seconds."""
    if not output_path:
        raise ValueError("output_path must be specified")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    voice = get_voice_for_language(language)

    try:
        logger.info("Synthesizing voiceover with Edge-TTS voice '%s'...", voice)
        asyncio.run(_synthesize_edge_tts(narration, voice, output_path))
        duration = get_media_duration(output_path)
        logger.info("Voiceover generated successfully: %s (duration: %.2fs)", output_path, duration)
        return duration
    except Exception as e:
        logger.warning("Edge-TTS failed (%s); generating synthetic fallback audio", e)
        return _generate_synthetic_fallback_audio(narration, output_path)
