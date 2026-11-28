import logging
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


def format_srt_timestamp(seconds: float) -> str:
    """Formats seconds into SRT timestamp format: HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int(round((seconds - int(seconds)) * 1000))
    if millis >= 1000:
        secs += 1
        millis = 0
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def generate_subtitles(scenes: List[Dict[str, Any]], output_path: str) -> str:
    """Generates an SRT subtitle file from scene narrations and durations."""
    if not output_path:
        raise ValueError("output_path must be specified")

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    srt_entries = []
    current_time = 0.0
    entry_index = 1

    for scene in scenes:
        narration = scene.get("narration", "").strip()
        duration = float(scene.get("duration_sec", 4.0))

        if not narration:
            current_time += duration
            continue

        words = narration.split()
        # If narration is long (> 10 words), split into 2 smaller chunks for better mobile readability
        if len(words) > 10:
            mid = len(words) // 2
            part1_words = " ".join(words[:mid])
            part2_words = " ".join(words[mid:])

            part1_dur = duration * (len(part1_words) / len(narration))
            part2_dur = duration - part1_dur

            # Part 1
            start_str = format_srt_timestamp(current_time)
            end_str = format_srt_timestamp(current_time + part1_dur)
            srt_entries.append(f"{entry_index}\n{start_str} --> {end_str}\n{part1_words}\n")
            entry_index += 1
            current_time += part1_dur

            # Part 2
            start_str = format_srt_timestamp(current_time)
            end_str = format_srt_timestamp(current_time + part2_dur)
            srt_entries.append(f"{entry_index}\n{start_str} --> {end_str}\n{part2_words}\n")
            entry_index += 1
            current_time += part2_dur
        else:
            start_str = format_srt_timestamp(current_time)
            end_str = format_srt_timestamp(current_time + duration)
            srt_entries.append(f"{entry_index}\n{start_str} --> {end_str}\n{narration}\n")
            entry_index += 1
            current_time += duration

    content = "\n".join(srt_entries)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(content)

    logger.info("Generated SRT subtitles at %s with %d entries", output_path, len(srt_entries))
    return output_path
