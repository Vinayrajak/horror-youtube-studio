"""
Audio Manager Module.
Handles background ambient horror music, comprehensive horror sound effects library (12+ SFX),
scene-timed audio cues, volume ducking, and master sound mixing.
"""

import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from horror_automation.config import MUSIC_DIR, SFX_DIR, BGM_VOLUME, VOICE_VOLUME
from horror_automation.utils.logger import logger
from horror_automation.utils.validators import get_media_duration

class AudioManager:
    """Manages audio sequencing, horror ambient drone, SFX triggers, and master mixdown."""

    @staticmethod
    def ensure_default_horror_ambience() -> Path:
        """
        Ensures a royalty-free eerie atmospheric horror drone track exists in assets/music.
        Synthesizes a deep binaural sub-bass ambient drone using FFmpeg audio synthesis.
        """
        MUSIC_DIR.mkdir(parents=True, exist_ok=True)
        default_track = MUSIC_DIR / "dark_ambient_drone.mp3"
        if default_track.exists() and default_track.stat().st_size > 5000:
            return default_track

        logger.info("Generating procedural atmospheric horror drone in assets/music/...")
        filter_expr = "aevalsrc=sin(55*2*PI*t)*0.25+sin(58.5*2*PI*t)*0.20+sin(110*2*PI*t)*0.08:s=44100:d=450"
        cmd = [
            "ffmpeg", "-y",
            "-f", "lavfi",
            "-i", filter_expr,
            "-af", "lowpass=f=400,volume=0.8",
            "-c:a", "libmp3lame",
            "-b:a", "192k",
            str(default_track)
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info("Procedural horror ambience generated successfully.")
            return default_track
        except Exception as e:
            logger.error(f"Failed to generate default ambience: {e}")
            return default_track

    @staticmethod
    def ensure_default_sfx_library() -> Dict[str, Path]:
        """
        Comprehensive library of 12 horror sound effects in assets/sound_effects/.
        Synthesizes realistic horror SFX if not already present.
        """
        SFX_DIR.mkdir(parents=True, exist_ok=True)
        sfx_defs = {
            "phone_ringing": "aevalsrc=(sin(753*2*PI*t)+sin(850*2*PI*t))*gt(mod(t\\,3)\\,1.2)*0.45:s=44100:d=4.0",
            "mobile_ringing": "aevalsrc=(sin(941*2*PI*t)+sin(1336*2*PI*t))*gt(mod(t\\,1.5)\\,0.6)*0.35:s=44100:d=3.0",
            "heartbeat": "aevalsrc=sin(48*2*PI*t)*exp(-6*mod(t\\,0.85))*0.9:s=44100:d=4.0",
            "door_creak": "aevalsrc=sin(280*2*PI*t+sin(12*2*PI*t)*40)*exp(-0.8*t)*0.4:s=44100:d=2.5",
            "metal_slam": "aevalsrc=sin(35*2*PI*t)*exp(-5*t)*1.0+sin(140*2*PI*t)*exp(-12*t)*0.5:s=44100:d=2.0",
            "sudden_thud": "aevalsrc=sin(42*2*PI*t)*exp(-8*t)*1.0:s=44100:d=1.5",
            "whisper": "anoisesrc=c=white:r=44100:a=0.15,bandpass=f=2400:w=800,volume=0.4",
            "clock_tick": "aevalsrc=sin(1200*2*PI*t)*exp(-45*mod(t\\,1.0))*0.6:s=44100:d=3.0",
            "footsteps": "aevalsrc=sin(60*2*PI*t)*exp(-15*mod(t\\,0.7))*0.8:s=44100:d=3.5",
            "violin_screech": "aevalsrc=sin((1800+sin(40*2*PI*t)*300)*2*PI*t)*0.35:s=44100:d=2.5",
            "suspense_riser": "aevalsrc=sin((60+exp(1.4*t)*25)*2*PI*t)*0.35:s=44100:d=4.0",
            "wind_howl": "anoisesrc=c=pink:r=44100:a=0.3,lowpass=f=500,volume=0.5",
            "heavy_breath": "anoisesrc=c=brown:r=44100:a=0.25,bandpass=f=350:w=150,volume=0.6"
        }

        sfx_files = {}
        for sfx_name, synth_filter in sfx_defs.items():
            sfx_file = SFX_DIR / f"{sfx_name}.mp3"
            sfx_files[sfx_name] = sfx_file
            if not sfx_file.exists() or sfx_file.stat().st_size < 1000:
                try:
                    if "anoisesrc" in synth_filter:
                        parts = synth_filter.split(",", 1)
                        cmd = [
                            "ffmpeg", "-y",
                            "-f", "lavfi",
                            "-i", f"{parts[0]}:d=4.0",
                            "-af", parts[1],
                            "-c:a", "libmp3lame",
                            "-b:a", "128k",
                            str(sfx_file)
                        ]
                    else:
                        cmd = [
                            "ffmpeg", "-y",
                            "-f", "lavfi",
                            "-i", synth_filter,
                            "-c:a", "libmp3lame",
                            "-b:a", "128k",
                            str(sfx_file)
                        ]
                    subprocess.run(cmd, check=True, capture_output=True)
                except Exception as e:
                    logger.warning(f"Could not synthesize SFX {sfx_name}: {e}")

        return sfx_files

    @staticmethod
    def get_all_sfx_library() -> Dict[str, Path]:
        """
        Returns all sound effects in SFX_DIR (both built-in and user-uploaded).
        Any uploaded file in SFX_DIR becomes immediately accessible across ALL projects.
        """
        AudioManager.ensure_default_sfx_library()
        sfx_dict: Dict[str, Path] = {}
        if SFX_DIR.exists():
            for f in sorted(SFX_DIR.iterdir()):
                if f.is_file() and f.suffix.lower() in [".mp3", ".wav", ".ogg", ".aac", ".m4a"]:
                    sfx_name = f.stem.lower().strip().replace(" ", "_")
                    sfx_dict[sfx_name] = f
        return sfx_dict

    @staticmethod
    def concatenate_scene_audios(scene_audio_paths: List[Path], output_master_path: Path) -> Tuple[bool, float]:
        """Concatenates all scene audio clips into one master voice track."""
        output_master_path.parent.mkdir(parents=True, exist_ok=True)
        concat_list_file = output_master_path.parent / "audio_concat_list.txt"
        
        valid_files = [p for p in scene_audio_paths if p.exists() and p.stat().st_size > 500]
        if not valid_files:
            logger.error("No valid audio files to concatenate.")
            return False, 0.0

        with open(concat_list_file, "w", encoding="utf-8") as f:
            for p in valid_files:
                f.write(f"file '{p.resolve().as_posix()}'\n")

        cmd = [
            "ffmpeg", "-y",
            "-f", "concat",
            "-safe", "0",
            "-i", str(concat_list_file),
            "-c:a", "libmp3lame",
            "-b:a", "192k",
            str(output_master_path)
        ]
        try:
            subprocess.run(cmd, check=True, capture_output=True)
            duration = get_media_duration(output_master_path)
            concat_list_file.unlink(missing_ok=True)
            return True, duration
        except Exception as e:
            logger.error(f"Failed to concatenate scene audios: {e}")
            concat_list_file.unlink(missing_ok=True)
            return False, 0.0

    @staticmethod
    def mix_master_audio(
        voice_path: Path,
        bgm_path: Optional[Path],
        output_mixed_path: Path,
        scenes: Optional[List[Dict[str, Any]]] = None,
        scene_durations: Optional[Dict[int, float]] = None,
        bgm_volume: float = BGM_VOLUME,
        voice_volume: float = VOICE_VOLUME
    ) -> bool:
        """
        Mixes master voiceover with creepy background music and timed horror sound effects.
        Voice stays at 100% full volume with normalize=0 so it never gets attenuated.
        """
        output_mixed_path.parent.mkdir(parents=True, exist_ok=True)
        voice_dur = get_media_duration(voice_path)
        if voice_dur <= 0:
            logger.error("Voice track duration is 0, cannot mix.")
            return False

        if not bgm_path or not bgm_path.exists():
            bgm_path = AudioManager.ensure_default_horror_ambience()

        sfx_lib = AudioManager.get_all_sfx_library()

        # Build list of timed SFX cues
        sfx_inputs = []
        sfx_filter_chains = []
        current_time = 0.0

        if scenes and scene_durations:
            for scene in scenes:
                s_num = scene.get("scene_number", 1)
                dur = scene_durations.get(s_num, scene.get("exact_duration_sec", 7.5))
                cue = str(scene.get("sfx_cue", "none")).strip().lower().replace(" ", "_")
                
                if cue and cue != "none" and cue in sfx_lib and sfx_lib[cue].exists():
                    sfx_path = sfx_lib[cue]
                    input_idx = 2 + len(sfx_inputs)
                    sfx_inputs.append(sfx_path)
                    delay_ms = int(current_time * 1000)
                    sfx_filter_chains.append(
                        f"[{input_idx}:a]adelay={delay_ms}|{delay_ms},volume=0.55[sfx_{len(sfx_inputs)}]"
                    )
                current_time += dur

        fade_start = max(0.1, voice_dur - 2.5)

        filter_parts = [
            f"[0:a]volume={voice_volume}[voice]",
            f"[1:a]volume={bgm_volume},afade=t=out:st={fade_start:.2f}:d=2.5[bgm]"
        ]
        
        mix_inputs = ["[voice]", "[bgm]"]
        if sfx_filter_chains:
            filter_parts.extend(sfx_filter_chains)
            for i in range(1, len(sfx_inputs) + 1):
                mix_inputs.append(f"[sfx_{i}]")

        filter_parts.append(
            f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:normalize=0:duration=first:dropout_transition=2[outa]"
        )

        filter_complex = ";".join(filter_parts)

        cmd = [
            "ffmpeg", "-y",
            "-i", str(voice_path),
            "-stream_loop", "-1",
            "-i", str(bgm_path)
        ]

        for sfx_p in sfx_inputs:
            cmd.extend(["-i", str(sfx_p)])

        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[outa]",
            "-t", str(voice_dur),
            "-c:a", "libmp3lame",
            "-b:a", "192k",
            str(output_mixed_path)
        ])

        try:
            subprocess.run(cmd, check=True, capture_output=True)
            logger.info(f"Master mixed audio with {len(sfx_inputs)} SFX cues rendered to {output_mixed_path.name}")
            return True
        except Exception as e:
            logger.error(f"Failed to mix master audio with SFX ({e}), attempting fallback mix...")
            basic_filter = (
                f"[0:a]volume={voice_volume}[v];"
                f"[1:a]volume={bgm_volume},afade=t=out:st={fade_start:.2f}:d=2.5[b];"
                f"[v][b]amix=inputs=2:normalize=0:duration=first[outa]"
            )
            fallback_cmd = [
                "ffmpeg", "-y",
                "-i", str(voice_path),
                "-stream_loop", "-1",
                "-i", str(bgm_path),
                "-filter_complex", basic_filter,
                "-map", "[outa]",
                "-t", str(voice_dur),
                "-c:a", "libmp3lame",
                "-b:a", "192k",
                str(output_mixed_path)
            ]
            try:
                subprocess.run(fallback_cmd, check=True, capture_output=True)
                return True
            except Exception as e2:
                logger.error(f"Fallback mix failed: {e2}")
                return False
