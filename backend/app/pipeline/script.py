import json
import logging
import re
from typing import List, Dict, Any
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


def _generate_fallback_script(topic: str, style: str, language: str, num_scenes: int) -> List[Dict[str, Any]]:
    """Generates structured template scenes when external LLM is not configured or unavailable."""
    is_id = language.lower().startswith("id")
    scenes = []

    if is_id:
        intro_narration = f"Tahukah kamu tentang {topic}? Mari kita bahas dalam video singkat ini."
        intro_query = f"{topic} pengenalan konsep visual menarik"
        scenes.append({"order": 1, "narration": intro_narration, "visual_query": intro_query})

        for i in range(2, num_scenes):
            sub_num = i - 1
            narration = f"Poin ke-{sub_num}: Dalam gaya {style}, hal utama dari {topic} adalah konsistensi dan fokus pada esensi."
            query = f"{topic} tips praktek langkah {sub_num}"
            scenes.append({"order": i, "narration": narration, "visual_query": query})

        outro_narration = f"Itulah pembahasan seputar {topic}. Simpan video ini dan bagikan ke temanmu!"
        outro_query = f"{topic} kesimpulan inspiratif"
        scenes.append({"order": num_scenes, "narration": outro_narration, "visual_query": outro_query})
    else:
        intro_narration = f"Have you ever thought about {topic}? Let's dive in."
        intro_query = f"{topic} introduction engaging concept"
        scenes.append({"order": 1, "narration": intro_narration, "visual_query": intro_query})

        for i in range(2, num_scenes):
            sub_num = i - 1
            narration = f"Key point #{sub_num}: With {style} focus, understanding {topic} requires consistency and daily application."
            query = f"{topic} practical action point {sub_num}"
            scenes.append({"order": i, "narration": narration, "visual_query": query})

        outro_narration = f"That wraps up our look into {topic}. Save this video and share it with someone who needs it!"
        outro_query = f"{topic} inspiring conclusion"
        scenes.append({"order": num_scenes, "narration": outro_narration, "visual_query": outro_query})

    return scenes


def _call_gemini_api(topic: str, style: str, language: str, num_scenes: int, api_key: str) -> List[Dict[str, Any]]:
    prompt = f"""You are a professional video scriptwriter. Create an engaging video script for short-form video.
Topic: {topic}
Style: {style}
Language: {language}
Target scenes count: {num_scenes}

Output MUST be a valid JSON array of objects with keys 'order' (integer starting at 1), 'narration' (string, voice-over line for the scene), and 'visual_query' (string, description for finding stock footage/images).
Return ONLY the raw JSON array.
"""
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={api_key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "response_mime_type": "application/json"},
    }

    with httpx.Client(timeout=30.0) as client:
        response = client.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]

        # Parse JSON
        parsed = json.loads(raw_text)
        if isinstance(parsed, list) and len(parsed) > 0:
            formatted_scenes = []
            for idx, item in enumerate(parsed, 1):
                formatted_scenes.append({
                    "order": idx,
                    "narration": str(item.get("narration", "")).strip(),
                    "visual_query": str(item.get("visual_query", topic)).strip(),
                })
            return formatted_scenes
        raise ValueError("Invalid JSON schema received from Gemini API")


def generate_script(
    topic: str,
    style: str = "edukasi",
    language: str = "id",
    duration_sec: int = 60,
) -> List[Dict[str, Any]]:
    """Generates scenes from prompt using LLM with graceful offline fallback."""
    num_scenes = max(3, min(8, round(duration_sec / 10)))

    if settings.GEMINI_API_KEY:
        try:
            logger.info("Generating script via Gemini API for topic: '%s'", topic)
            return _call_gemini_api(topic, style, language, num_scenes, settings.GEMINI_API_KEY)
        except Exception as e:
            logger.warning("Gemini API call failed (%s); falling back to built-in generator", e)

    logger.info("Using built-in script generator for topic: '%s'", topic)
    return _generate_fallback_script(topic, style, language, num_scenes)
