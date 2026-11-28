import hashlib
import logging
from pathlib import Path
import subprocess
from typing import Tuple
import httpx
from PIL import Image, ImageDraw

from app.core.config import settings

logger = logging.getLogger(__name__)

ASPECT_DIMENSIONS = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "1:1": (1080, 1080),
}


def get_dimensions(aspect_ratio: str) -> Tuple[int, int]:
    return ASPECT_DIMENSIONS.get(aspect_ratio, (1080, 1920))


def _generate_synthetic_visual_clip(
    visual_query: str,
    aspect_ratio: str,
    target_duration_sec: float,
    output_path: str,
) -> str:
    """Generates a high quality themed video clip matching aspect ratio and duration."""
    width, height = get_dimensions(aspect_ratio)

    # Derive deterministic pleasing color palette based on visual_query
    hash_val = int(hashlib.md5(visual_query.encode()).hexdigest(), 16)
    palettes = [
        ((15, 23, 42), (59, 130, 246)),   # Slate & Blue
        ((24, 24, 27), (236, 72, 153)),   # Zinc & Pink
        ((17, 24, 39), (16, 185, 129)),   # Gray & Emerald
        ((30, 27, 75), (168, 85, 247)),   # Indigo & Purple
        ((43, 22, 10), (245, 158, 11)),   # Dark amber & Orange
    ]
    bg_color, accent_color = palettes[hash_val % len(palettes)]

    # Create visual frame
    img = Image.new("RGB", (width, height), color=bg_color)
    draw = ImageDraw.Draw(img)

    # Decorative border & layout
    margin = int(min(width, height) * 0.05)
    draw.rectangle(
        [margin, margin, width - margin, height - margin],
        outline=accent_color,
        width=int(min(width, height) * 0.005) or 2,
    )

    # Add subtitle/topic card container
    card_w = int(width * 0.8)
    card_h = int(height * 0.25)
    card_x0 = (width - card_w) // 2
    card_y0 = (height - card_h) // 2
    draw.rounded_rectangle(
        [card_x0, card_y0, card_x0 + card_w, card_y0 + card_h],
        radius=20,
        fill=(bg_color[0] + 15, bg_color[1] + 15, bg_color[2] + 20),
        outline=accent_color,
        width=3,
    )

    # Save temporary frame
    frame_path = f"{output_path}.frame.png"
    img.save(frame_path)

    # Render clip with ffmpeg
    cmd = [
        "ffmpeg",
        "-y",
        "-loop",
        "1",
        "-i",
        frame_path,
        "-c:v",
        "libx264",
        "-t",
        str(target_duration_sec),
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        str(output_path),
    ]
    try:
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
    finally:
        if Path(frame_path).exists():
            Path(frame_path).unlink()

    return output_path


def _fetch_pexels_video(
    visual_query: str,
    aspect_ratio: str,
    target_duration_sec: float,
    output_path: str,
    api_key: str,
) -> str:
    orientation = "portrait" if aspect_ratio == "9:16" else ("landscape" if aspect_ratio == "16:9" else "square")
    url = f"https://api.pexels.com/videos/search?query={visual_query}&per_page=1&orientation={orientation}"
    headers = {"Authorization": api_key}

    with httpx.Client(timeout=15.0) as client:
        res = client.get(url, headers=headers)
        res.raise_for_status()
        data = res.json()
        videos = data.get("videos", [])
        if not videos:
            raise ValueError(f"No stock video found on Pexels for '{visual_query}'")

        video_files = videos[0].get("video_files", [])
        if not video_files:
            raise ValueError("No video file link found in Pexels result")

        # Pick best resolution
        download_url = video_files[0]["link"]
        temp_dl = f"{output_path}.raw.mp4"

        with client.stream("GET", download_url) as stream:
            with open(temp_dl, "wb") as f:
                for chunk in stream.iter_bytes():
                    f.write(chunk)

        width, height = get_dimensions(aspect_ratio)
        # Scale and crop to target duration
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            temp_dl,
            "-t",
            str(target_duration_sec),
            "-vf",
            f"scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-an",
            str(output_path),
        ]
        try:
            subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        finally:
            if Path(temp_dl).exists():
                Path(temp_dl).unlink()

        return output_path


def fetch_visual(
    visual_query: str,
    aspect_ratio: str = "9:16",
    target_duration_sec: float = 4.0,
    output_path: str = "",
) -> str:
    """Fetches stock footage or generates themed visual clip matching aspect ratio and duration."""
    if not output_path:
        raise ValueError("output_path must be specified")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    if settings.PEXELS_API_KEY:
        try:
            logger.info("Searching Pexels video for query '%s'...", visual_query)
            return _fetch_pexels_video(
                visual_query,
                aspect_ratio,
                target_duration_sec,
                output_path,
                settings.PEXELS_API_KEY,
            )
        except Exception as e:
            logger.warning("Pexels fetch failed (%s); falling back to visual synthesis", e)

    logger.info("Generating synthetic visual clip for query '%s' (%s, %.1fs)", visual_query, aspect_ratio, target_duration_sec)
    return _generate_synthetic_visual_clip(visual_query, aspect_ratio, target_duration_sec, output_path)
