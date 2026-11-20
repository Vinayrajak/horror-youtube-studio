"""
Validation utilities for files, FFmpeg, and environment configurations.
"""

import shutil
import subprocess
from pathlib import Path
from typing import Dict, Any, Tuple
from PIL import Image
from horror_automation.utils.logger import logger

def check_ffmpeg() -> Dict[str, Any]:
    """Checks whether FFmpeg and ffprobe are available and tests NVENC support."""
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    
    if not ffmpeg_bin:
        return {"available": False, "nvenc": False, "error": "FFmpeg not found in system PATH."}
    
    # Check NVENC support by attempting to encode 1 test frame
    nvenc_available = False
    try:
        test_cmd = [
            ffmpeg_bin, "-y",
            "-f", "lavfi", "-i", "color=c=black:s=64x64:d=0.1",
            "-c:v", "h264_nvenc",
            "-f", "null", "-"
        ]
        res = subprocess.run(test_cmd, capture_output=True, text=True, timeout=5)
        if res.returncode == 0:
            nvenc_available = True
        else:
            logger.info("NVENC not supported by current driver, using high-quality CPU libx264.")
    except Exception as e:
        logger.warning(f"Failed to check NVENC encoder: {e}")

    return {
        "available": True,
        "ffmpeg_path": ffmpeg_bin,
        "ffprobe_path": ffprobe_bin,
        "nvenc": nvenc_available,
        "error": None
    }

def validate_image_file(image_path: Path, min_width: int = 1280, min_height: int = 720) -> Tuple[bool, str]:
    """Validates that the file is a readable image with reasonable dimensions."""
    if not image_path.exists():
        return False, f"File does not exist: {image_path}"
    
    try:
        with Image.open(image_path) as img:
            w, h = img.size
            if w < min_width or h < min_height:
                return False, f"Image resolution too low ({w}x{h}), expected at least {min_width}x{min_height}"
            return True, f"Valid image ({w}x{h})"
    except Exception as e:
        return False, f"Invalid image file: {e}"

def get_media_duration(file_path: Path) -> float:
    """Returns media duration in seconds using ffprobe."""
    if not file_path.exists():
        return 0.0
    
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(file_path)
    ]
    try:
        output = subprocess.check_output(cmd, stderr=subprocess.DEVNULL, timeout=10).decode("utf-8").strip()
        return float(output)
    except Exception as e:
        logger.error(f"Error measuring media duration for {file_path}: {e}")
        return 0.0
