"""
Cinematic Video Editor Module.
Renders 1080p 30fps MP4 horror story videos using FFmpeg.
Applies dynamic Ken Burns animations (zoom-in, zoom-out, pan-left, pan-right),
audio track mixing, and subtitle burning.
"""

import shutil
import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from PIL import Image, ImageOps
from horror_automation.config import (
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    VIDEO_FPS,
    KEN_BURNS_ZOOM_RATIO
)
from horror_automation.utils.logger import logger
from horror_automation.utils.validators import check_ffmpeg, get_media_duration

class VideoEditor:
    """Orchestrates cinematic Ken Burns rendering, audio-video synchronization, and final MP4 export."""

    def __init__(self, project_manager):
        self.pm = project_manager
        self.ffmpeg_info = check_ffmpeg()
        self.use_nvenc = self.ffmpeg_info.get("nvenc", False)

    def _get_encoder_args(self) -> List[str]:
        """Returns hardware accelerated or fast, low-memory CPU video encoder arguments."""
        if self.use_nvenc:
            return ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "22", "-pix_fmt", "yuv420p"]
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-threads", "2", "-pix_fmt", "yuv420p"]

    def _prepare_zoom_source(self, image_path: Path, prep_path: Path) -> Path:
        """Pre-scales input image once to 2240x1260 (16:9) to avoid 4K FFmpeg CPU/RAM bottlenecks."""
        try:
            with Image.open(image_path) as im:
                rgb_im = im.convert("RGB")
                fitted = ImageOps.fit(rgb_im, (2240, 1260), method=Image.Resampling.LANCZOS)
                fitted.save(prep_path, format="PNG")
            return prep_path
        except Exception as e:
            logger.warning(f"Image pre-scale skipped for {image_path.name}: {e}")
            return image_path

    def render_scene_clip(
        self,
        image_path: Path,
        duration: float,
        output_clip_path: Path,
        motion_style: str = "zoom_in"
    ) -> bool:
        """
        Renders an animated Ken Burns video clip from a single image for the specified duration.
        """
        output_clip_path.parent.mkdir(parents=True, exist_ok=True)
        total_frames = max(24, int(round(duration * VIDEO_FPS)))

        prep_path = output_clip_path.with_suffix(".prep.png")
        src_image = self._prepare_zoom_source(image_path, prep_path)

        # Always maintain a safe minimum zoom buffer (1.12+) so black edges are mathematically impossible
        if motion_style == "zoom_out":
            zoom_expr = f"1.26 - 0.14*(on/{total_frames})"
            x_expr = "(iw-iw/zoom)/2"
            y_expr = "(ih-ih/zoom)/2"
        elif motion_style == "pan_right":
            zoom_expr = "1.22"
            x_expr = f"(iw-iw/zoom)*(0.20 + 0.60*(on/{total_frames}))"
            y_expr = "(ih-ih/zoom)/2"
        elif motion_style == "pan_left":
            zoom_expr = "1.22"
            x_expr = f"(iw-iw/zoom)*(0.80 - 0.60*(on/{total_frames}))"
            y_expr = "(ih-ih/zoom)/2"
        elif motion_style == "tilt_down":
            zoom_expr = "1.20"
            x_expr = "(iw-iw/zoom)/2"
            y_expr = f"(ih-ih/zoom)*(0.25 + 0.50*(on/{total_frames}))"
        else:  # Default zoom_in
            zoom_expr = f"1.12 + 0.14*(on/{total_frames})"
            x_expr = "(iw-iw/zoom)/2"
            y_expr = "(ih-ih/zoom)/2"

        # Single-frame input (NO -loop 1) + pre-scaled 2240x1260 avoids 4K per-frame re-scaling & OOM
        filter_str = (
            f"zoompan=z='{zoom_expr}':x='{x_expr}':y='{y_expr}':d={total_frames}:s={VIDEO_WIDTH}x{VIDEO_HEIGHT}:fps={VIDEO_FPS}"
        )

        cmd = [
            "ffmpeg", "-nostdin", "-y",
            "-i", str(src_image),
            "-vf", filter_str,
            "-t", f"{duration:.3f}",
            *self._get_encoder_args(),
            str(output_clip_path)
        ]

        try:
            res = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
            if res.returncode != 0:
                logger.error(f"FFmpeg scene render error: {res.stderr}")
                return False
            return True
        except Exception as e:
            logger.error(f"Exception rendering scene clip: {e}")
            return False
        finally:
            prep_path.unlink(missing_ok=True)

    def render_full_video(
        self,
        scenes: List[Dict[str, Any]],
        mixed_audio_path: Path,
        subtitle_path: Optional[Path],
        output_video_path: Path,
        burn_subtitles: bool = True,
        progress_callback=None
    ) -> Tuple[bool, str]:
        """
        Renders all scenes with alternating Ken Burns effects, stitches them,
        merges mixed audio, and burns subtitles.
        """
        output_video_path.parent.mkdir(parents=True, exist_ok=True)
        temp_clips_dir = self.pm.output_dir / "temp_clips"
        temp_clips_dir.mkdir(parents=True, exist_ok=True)
        
        motion_styles = ["zoom_in", "zoom_out", "pan_right", "pan_left", "tilt_down"]
        clip_paths = []
        total_scenes = len(scenes)

        # 1. Render each scene video clip
        for idx, scene in enumerate(scenes):
            s_num = scene.get("scene_number", idx + 1)
            img_path = self.pm.get_scene_image_path(s_num)
            if not img_path or not img_path.exists():
                logger.warning(f"Scene {s_num} image missing, auto-generating fallback horror card...")
                fallback_path = self.pm.images_dir / f"scene_{s_num:02d}.png"
                from horror_automation.modules.image_generator import create_fallback_cinematic_card
                create_fallback_cinematic_card(scene.get("narration_text", f"Scene {s_num}")[:35], fallback_path, s_num)
                img_path = fallback_path

            audio_path = self.pm.get_scene_audio_path(s_num)
            duration = get_media_duration(audio_path)
            if duration <= 0.5:
                duration = scene.get("exact_duration_sec", scene.get("estimated_duration_sec", 10.0))

            clip_path = temp_clips_dir / f"clip_{s_num:02d}.mp4"
            motion = motion_styles[idx % len(motion_styles)]

            if progress_callback:
                progress_callback(idx + 1, total_scenes, f"Rendering Ken Burns clip for Scene {s_num} ({motion})...")

            success = self.render_scene_clip(img_path, duration, clip_path, motion_style=motion)
            if not success:
                return False, f"Failed rendering clip for Scene {s_num}"
            clip_paths.append(clip_path)

        # 2. Concat video clips
        if progress_callback:
            progress_callback(total_scenes, total_scenes, "Stitching video clips together...")

        concat_list_file = temp_clips_dir / "clips_manifest.txt"
        with open(concat_list_file, "w", encoding="utf-8") as f:
            for cp in clip_paths:
                f.write(f"file '{cp.resolve().as_posix()}'\n")

        raw_video_path = temp_clips_dir / "raw_video_stitched.mp4"
        concat_cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list_file),
            "-c", "copy",
            str(raw_video_path)
        ]
        res = subprocess.run(concat_cmd, capture_output=True, text=True)
        if res.returncode != 0:
            return False, f"Failed concatenating video clips: {res.stderr}"

        # 3. Final Mux: Video + Mixed Audio + Subtitles (write atomically to temp file first)
        if progress_callback:
            progress_callback(total_scenes, total_scenes, "Muxing final audio and burning subtitles...")

        temp_final_out = temp_clips_dir / "final_mux.tmp.mp4"
        cmd_final = [
            "ffmpeg", "-nostdin", "-y",
            "-i", str(raw_video_path),
            "-i", str(mixed_audio_path)
        ]

        # Subtitle burning filter if requested
        if burn_subtitles and subtitle_path and subtitle_path.exists():
            temp_sub = temp_clips_dir / "burn_sub.srt"
            shutil.copy2(subtitle_path, temp_sub)
            clean_sub_path = temp_sub.resolve().as_posix().replace(":", "\\:")
            cmd_final.extend(["-vf", f"subtitles='{clean_sub_path}'"])
            cmd_final.extend(self._get_encoder_args())
        else:
            cmd_final.extend(["-c:v", "copy"])

        cmd_final.extend([
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            "-shortest",
            str(temp_final_out)
        ])

        final_res = subprocess.run(cmd_final, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        if final_res.returncode != 0 or not temp_final_out.exists() or get_media_duration(temp_final_out) <= 0.5:
            shutil.rmtree(temp_clips_dir, ignore_errors=True)
            return False, f"Final video muxing failed: {final_res.stderr}"

        shutil.move(str(temp_final_out), str(output_video_path))

        # Clean up temporary clips
        shutil.rmtree(temp_clips_dir, ignore_errors=True)
        concat_list_file.unlink(missing_ok=True)

        logger.info(f"Final 1080p horror video rendered successfully to {output_video_path}")
        return True, str(output_video_path)
