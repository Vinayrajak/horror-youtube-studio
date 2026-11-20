"""
Subtitle Generation Module.
Generates synchronized SRT and stylized ASS subtitles based on scene narration and exact audio timings.
"""

from pathlib import Path
from typing import List, Dict, Any

def format_timestamp_srt(seconds: float) -> str:
    """Formats float seconds into SRT timestamp format: HH:MM:SS,mmm"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    millis = int((seconds - int(seconds)) * 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"

def format_timestamp_ass(seconds: float) -> str:
    """Formats float seconds into ASS timestamp format: H:MM:SS.cc"""
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    centis = int(((seconds - int(seconds)) * 100))
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"

class SubtitleGenerator:
    """Handles generating SRT and stylized ASS subtitle tracks."""

    @staticmethod
    def generate_srt(scenes: List[Dict[str, Any]], output_path: Path, scene_durations: Dict[int, float]) -> Path:
        """
        Creates an SRT file where each scene's narration is broken down into readable
        phrases synchronized with the audio duration.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        current_time = 0.0
        subtitle_index = 1
        srt_lines = []

        for scene in scenes:
            s_num = scene.get("scene_number", 1)
            text = scene.get("narration_text", "").strip()
            duration = scene_durations.get(s_num, scene.get("exact_duration_sec", 10.0))

            # Split narration into 1 to 3 manageable chunks (sentences or clauses)
            sentences = [s.strip() for s in text.replace(";", ".").split(".") if s.strip()]
            if not sentences:
                sentences = [text]

            chunk_duration = duration / len(sentences)
            for chunk in sentences:
                start_sec = current_time
                end_sec = current_time + chunk_duration
                
                srt_lines.append(str(subtitle_index))
                srt_lines.append(f"{format_timestamp_srt(start_sec)} --> {format_timestamp_srt(end_sec)}")
                srt_lines.append(chunk)
                srt_lines.append("")
                
                subtitle_index += 1
                current_time = end_sec

        output_path.write_text("\n".join(srt_lines), encoding="utf-8")
        return output_path

    @staticmethod
    def generate_ass(scenes: List[Dict[str, Any]], output_path: Path, scene_durations: Dict[int, float]) -> Path:
        """
        Creates an ASS subtitle file with cinematic styling:
        Bold, glowing white font, heavy dark outline for readability over dark horror imagery.
        """
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        ass_header = """[Script Info]
Title: Horror Story Subtitles
ScriptType: v4.00+
Collisions: Normal
PlayDepth: 0
Timer: 100.0000

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: HorrorSub,Arial,24,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,2,40,40,45,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
        dialogue_lines = []
        current_time = 0.0

        for scene in scenes:
            s_num = scene.get("scene_number", 1)
            text = scene.get("narration_text", "").strip()
            duration = scene_durations.get(s_num, scene.get("exact_duration_sec", 10.0))

            sentences = [s.strip() for s in text.replace(";", ".").split(".") if s.strip()]
            if not sentences:
                sentences = [text]

            chunk_duration = duration / len(sentences)
            for chunk in sentences:
                start_str = format_timestamp_ass(current_time)
                end_str = format_timestamp_ass(current_time + chunk_duration)
                dialogue_lines.append(f"Dialogue: 0,{start_str},{end_str},HorrorSub,,0,0,0,,{chunk}")
                current_time += chunk_duration

        content = ass_header + "\n".join(dialogue_lines)
        output_path.write_text(content, encoding="utf-8")
        return output_path
