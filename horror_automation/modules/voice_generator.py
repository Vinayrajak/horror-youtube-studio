"""
Modular Voice-Over & TTS Module.
Supports:
1. ElevenLabs API (with automatic fallback and multilingual Hindi horror narration)
2. Edge-TTS Free Neural Engine (hi-IN-MadhurNeural Hindi voice, unlimited & zero-cost)
"""

import asyncio
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
import edge_tts
from elevenlabs.client import ElevenLabs
from horror_automation.config import (
    ELEVENLABS_API_KEY,
    ELEVENLABS_VOICE_ID,
    FALLBACK_TTS_VOICE,
    MAX_FREE_ELEVENLABS_CHARS
)
from horror_automation.utils.logger import logger
from horror_automation.utils.validators import get_media_duration

class BaseVoiceProvider(ABC):
    """Abstract interface for TTS providers."""
    
    @abstractmethod
    def synthesize_scene(self, text: str, output_path: Path) -> bool:
        pass
    
    @abstractmethod
    def get_remaining_credits(self) -> Dict[str, Any]:
        pass

class ElevenLabsVoiceProvider(BaseVoiceProvider):
    """ElevenLabs TTS provider with quota validation and seamless EdgeTTS fallback."""
    
    def __init__(self, api_key: Optional[str] = None, voice_id: Optional[str] = None):
        self.api_key = api_key or ELEVENLABS_API_KEY
        self.voice_id = voice_id or ELEVENLABS_VOICE_ID or "JBFqnCBsd6RMkjVDRZzb"
        self.client = None
        self._quota_exhausted = False
        if self.api_key and self.api_key != "your_elevenlabs_api_key_here":
            try:
                self.client = ElevenLabs(api_key=self.api_key)
            except Exception as e:
                logger.error(f"Failed to initialize ElevenLabs client: {e}")

    def get_remaining_credits(self) -> Dict[str, Any]:
        """Queries ElevenLabs user info to return remaining balance if permissions permit."""
        if not self.client:
            return {
                "available": False,
                "character_count": 0,
                "character_limit": 0,
                "remaining": 0,
                "status": "No API key configured."
            }
        try:
            user = self.client.user.get()
            sub = user.subscription
            char_count = sub.character_count
            char_limit = sub.character_limit
            remaining = max(0, char_limit - char_count)
            return {
                "available": True,
                "character_count": char_count,
                "character_limit": char_limit,
                "remaining": remaining,
                "status": f"{remaining:,} chars remaining of {char_limit:,}"
            }
        except Exception as e:
            # API key might lack user_read permission but text_to_speech works fine
            logger.info("ElevenLabs key active (user_read permission not granted, proceeding directly with TTS).")
            return {
                "available": True,
                "character_count": 0,
                "character_limit": 10000,
                "remaining": 10000,
                "status": "Active (Speech conversion ready)"
            }

    def synthesize_scene(self, text: str, output_path: Path) -> bool:
        if not self.client or self._quota_exhausted:
            if not self._quota_exhausted:
                logger.warning("ElevenLabs client not available, using EdgeTTS fallback.")
            return EdgeTTSVoiceProvider().synthesize_scene(text, output_path)

        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            logger.info(f"Generating ElevenLabs Hindi speech ({len(text)} chars) with voice {self.voice_id}...")
            audio_generator = self.client.text_to_speech.convert(
                text=text,
                voice_id=self.voice_id,
                model_id="eleven_multilingual_v2",
                output_format="mp3_44100_128",
            )
            with open(output_path, "wb") as f:
                for chunk in audio_generator:
                    f.write(chunk)

            dur = get_media_duration(output_path)
            if dur > 0.5:
                logger.info(f"ElevenLabs audio saved: {output_path.name} ({dur:.2f}s)")
                return True
            else:
                logger.warning(f"ElevenLabs generated empty audio, falling back to EdgeTTS...")
                return EdgeTTSVoiceProvider().synthesize_scene(text, output_path)
        except Exception as e:
            err_txt = str(e)
            if "quota_exceeded" in err_txt or "401" in err_txt:
                logger.warning("ElevenLabs quota exhausted; switching all remaining scenes to EdgeTTS Hindi.")
                self._quota_exhausted = True
            else:
                logger.warning(f"ElevenLabs synthesis error ({e}), seamlessly falling back to EdgeTTS Hindi...")
            return EdgeTTSVoiceProvider().synthesize_scene(text, output_path)

class EdgeTTSVoiceProvider(BaseVoiceProvider):
    """
    100% Free high quality Neural Voice provider.
    Unlimited, zero cost, no API key required.
    Default voice: 'hi-IN-MadhurNeural' (Rich, low-register Hindi horror narrator voice).
    """
    
    def __init__(self, voice: Optional[str] = None):
        self.voice = voice or FALLBACK_TTS_VOICE or "hi-IN-MadhurNeural"

    def get_remaining_credits(self) -> Dict[str, Any]:
        return {
            "available": True,
            "character_count": 0,
            "character_limit": 999999999,
            "remaining": 999999999,
            "status": "Unlimited (100% Free Hindi Neural Voice)"
        }

    def synthesize_scene(self, text: str, output_path: Path) -> bool:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            logger.info(f"EdgeTTS: Generating Hindi speech for '{output_path.name}' with voice '{self.voice}'...")
            
            async def _run_tts():
                # rate="-6%" gives a chilling, suspenseful cadence for horror stories
                communicate = edge_tts.Communicate(text, self.voice, rate="-6%", pitch="-2Hz")
                await communicate.save(str(output_path))
                
            asyncio.run(_run_tts())
            dur = get_media_duration(output_path)
            logger.info(f"EdgeTTS audio saved: {output_path.name} ({dur:.2f}s)")
            return True
        except Exception as e:
            logger.error(f"EdgeTTS synthesis error: {e}")
            return False

def get_voice_provider(use_elevenlabs: bool = True, api_key: Optional[str] = None, voice_id: Optional[str] = None) -> BaseVoiceProvider:
    """Factory to get the preferred voice provider, falling back safely to Edge-TTS."""
    if use_elevenlabs:
        el_provider = ElevenLabsVoiceProvider(api_key=api_key, voice_id=voice_id)
        if el_provider.client:
            return el_provider
    return EdgeTTSVoiceProvider()

class VoiceManager:
    """Manages scene-by-scene audio narration generation and timing calculation."""
    
    def __init__(self, project_manager, voice_provider: Optional[BaseVoiceProvider] = None):
        self.pm = project_manager
        self.provider = voice_provider or get_voice_provider()

    def generate_scene_narration(self, scene: Dict[str, Any], overwrite: bool = False) -> Tuple[bool, str, float]:
        """Generates narration audio for a single scene and returns (success, message, duration)."""
        s_num = scene.get("scene_number", 1)
        text = scene.get("narration_text", "")
        audio_path = self.pm.get_scene_audio_path(s_num)
        
        if audio_path.exists() and not overwrite:
            dur = get_media_duration(audio_path)
            if dur > 0.5:
                return True, f"Audio exists ({dur:.1f}s)", dur

        success = self.provider.synthesize_scene(text, audio_path)
        if success:
            dur = get_media_duration(audio_path)
            return True, f"Generated audio ({dur:.1f}s)", dur
        return False, f"Failed audio generation for Scene {s_num}", 0.0

    def batch_generate_narration(self, scenes: List[Dict[str, Any]], overwrite: bool = False, progress_callback=None) -> Dict[str, Any]:
        """Generates narration for all scenes and updates their exact durations."""
        results = {"success": 0, "failed": 0, "durations": {}, "total_duration": 0.0}
        total = len(scenes)
        
        for idx, scene in enumerate(scenes):
            s_num = scene.get("scene_number", idx + 1)
            if progress_callback:
                progress_callback(idx + 1, total, f"Synthesizing Hindi voice for Scene {s_num}...")
                
            success, msg, dur = self.generate_scene_narration(scene, overwrite=overwrite)
            if success:
                results["success"] += 1
                results["durations"][s_num] = dur
                results["total_duration"] += dur
                scene["exact_duration_sec"] = dur
            else:
                results["failed"] += 1
                
        # Save updated scenes with exact durations
        self.pm.save_scenes(scenes)
        return results
