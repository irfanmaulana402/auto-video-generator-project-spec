import logging
import os
from pathlib import Path
import subprocess
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


def escape_ffmpeg_path(path_str: str) -> str:
    """Escapes special characters in file paths for ffmpeg filter syntax."""
    return path_str.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def _run_ffmpeg_command(cmd: List[str], desc: str) -> None:
    logger.debug("Executing ffmpeg [%s]: %s", desc, " ".join(cmd))
    res = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if res.returncode != 0:
        stderr_msg = res.stderr.decode("utf-8", errors="replace")
        logger.error("FFmpeg error during %s:\n%s", desc, stderr_msg[-1000:])
        raise RuntimeError(f"FFmpeg failed during {desc} with exit code {res.returncode}: {stderr_msg[-300:]}")


def render_video(
    scenes: List[Dict[str, Any]],
    subtitle_path: Optional[str],
    aspect_ratio: str,
    output_path: str,
    music_path: Optional[str] = None,
) -> str:
    """Assembles scene visual clips, voiceover tracks, and burned-in subtitles into final MP4."""
    if not output_path:
        raise ValueError("output_path must be specified")

    if not scenes:
        raise ValueError("Cannot render video without scenes")

    output_p = Path(output_path)
    output_p.parent.mkdir(parents=True, exist_ok=True)
    temp_dir = output_p.parent / f"tmp_{output_p.stem}"
    temp_dir.mkdir(parents=True, exist_ok=True)

    scene_mp4s: List[str] = []

    try:
        # Step 1: Merge each scene's visual clip and audio track
        for idx, scene in enumerate(scenes):
            clip_path = scene.get("clip_path")
            audio_path = scene.get("audio_path")
            scene_target = str(temp_dir / f"scene_{idx:03d}.mp4")

            if not clip_path or not Path(clip_path).exists():
                raise FileNotFoundError(f"Missing visual clip for scene {idx + 1}: {clip_path}")

            cmd = ["ffmpeg", "-y", "-i", clip_path]

            if audio_path and Path(audio_path).exists():
                cmd.extend(["-i", audio_path, "-c:v", "copy", "-c:a", "aac", "-shortest", scene_target])
            else:
                # If no audio track, output silent clip
                cmd.extend(["-c:v", "copy", "-an", scene_target])

            logger.info("Assembling scene %d/%d...", idx + 1, len(scenes))
            _run_ffmpeg_command(cmd, f"assembling scene {idx + 1}")
            scene_mp4s.append(scene_target)

        # Step 2: Concatenate scene videos using relative file names in list
        concat_list_file = temp_dir / "concat_list.txt"
        with open(concat_list_file, "w", encoding="utf-8") as f:
            for s in scene_mp4s:
                # Use filename only because concat demuxer resolves relative to the list file
                f.write(f"file '{Path(s).name}'\n")

        concatenated_raw = str(temp_dir / "concatenated_raw.mp4")
        concat_cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_list_file),
            "-c",
            "copy",
            concatenated_raw,
        ]
        logger.info("Concatenating %d scene clips...", len(scene_mp4s))
        _run_ffmpeg_command(concat_cmd, "concatenating scenes")

        # Step 3: Burn subtitles if present
        if subtitle_path and Path(subtitle_path).exists():
            escaped_sub = escape_ffmpeg_path(str(Path(subtitle_path).resolve()))
            font_size = "20" if aspect_ratio == "9:16" else "18"
            margin_v = "60" if aspect_ratio == "9:16" else "30"
            sub_filter = (
                f"subtitles={escaped_sub}:force_style='FontSize={font_size},"
                f"PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,BorderStyle=3,Outline=2,MarginV={margin_v}'"
            )

            burn_cmd = [
                "ffmpeg",
                "-y",
                "-i",
                concatenated_raw,
                "-vf",
                sub_filter,
                "-c:a",
                "copy",
                str(output_path),
            ]
            logger.info("Burning subtitles onto final MP4: %s", output_path)
            _run_ffmpeg_command(burn_cmd, "burning subtitles")
        else:
            logger.info("No subtitles to burn. Finalizing output: %s", output_path)
            if Path(output_path).exists():
                Path(output_path).unlink()
            Path(concatenated_raw).rename(output_path)

        logger.info("Render complete! Saved output to: %s", output_path)
        return output_path

    finally:
        # Cleanup temporary files
        try:
            for f in temp_dir.glob("*"):
                f.unlink(missing_ok=True)
            temp_dir.rmdir()
        except Exception as e:
            logger.warning("Failed cleaning temporary render directory: %s", e)
