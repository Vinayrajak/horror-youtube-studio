"""
File and Project directory management.
Handles project creation, reading/writing story scripts, scene JSONs,
and image/audio assets.
"""

import re
import json
from pathlib import Path
from typing import Dict, Any, List, Optional
from horror_automation.config import PROJECTS_DIR
from horror_automation.utils.logger import logger

def sanitize_slug(name: str) -> str:
    """Converts a title or topic into a safe filesystem slug."""
    slug = re.sub(r'[^\w\s-]', '', name).strip().lower()
    slug = re.sub(r'[-\s]+', '_', slug)
    return slug[:50] or "horror_project"

class ProjectManager:
    """Manages the directories and artifacts for a single horror story project."""
    
    def __init__(self, project_name: str):
        self.slug = sanitize_slug(project_name)
        self.project_dir = PROJECTS_DIR / self.slug
        self.images_dir = self.project_dir / "images"
        self.audio_dir = self.project_dir / "audio"
        self.subtitles_dir = self.project_dir / "subtitles"
        self.output_dir = self.project_dir / "output"
        
        self.script_file = self.project_dir / "script.txt"
        self.scenes_file = self.project_dir / "scenes.json"
        self.metadata_file = self.project_dir / "metadata.json"
        self.prompts_export_file = self.project_dir / "image_prompts.txt"
        
        self._initialize_structure()

    def _initialize_structure(self):
        """Creates all required project subdirectories."""
        for d in [self.images_dir, self.audio_dir, self.subtitles_dir, self.output_dir]:
            d.mkdir(parents=True, exist_ok=True)

    def save_script(self, title: str, script_text: str, description: str = "", tags: List[str] = None, topic: str = "", character_guidance: str = "", category: str = "", **kwargs):
        """Saves the story script, description, and generation metadata."""
        content = f"TITLE: {title}\n\nDESCRIPTION:\n{description}\n\nTAGS: {', '.join(tags or [])}\n\n" + "="*50 + "\n\nSCRIPT:\n" + script_text
        self.script_file.write_text(content, encoding="utf-8")
        
        # Save metadata
        meta = {
            "title": title,
            "description": description,
            "tags": tags or [],
            "slug": self.slug,
            "topic": topic or kwargs.get("topic", ""),
            "character_guidance": character_guidance or kwargs.get("character_guidance", ""),
            "category": category or kwargs.get("category", "")
        }
        self.metadata_file.write_text(json.dumps(meta, indent=2, ensure_ascii=False), encoding="utf-8")

    def load_script(self) -> Dict[str, Any]:
        """Loads script and metadata if available."""
        if not self.metadata_file.exists():
            return {}
        try:
            return json.loads(self.metadata_file.read_text(encoding="utf-8"))
        except Exception as e:
            logger.error(f"Failed to load script metadata: {e}")
            return {}

    def save_scenes(self, scenes_data: List[Dict[str, Any]]):
        """Saves scene breakdown as JSON and exports a human-readable prompts file with Character Lock."""
        self.scenes_file.write_text(json.dumps(scenes_data, indent=2, ensure_ascii=False), encoding="utf-8")
        
        char_bible = scenes_data[0].get("character_description", "Mark: 29yo man, dark disheveled hair, light stubble, sharp jaw, wearing charcoal canvas jacket over grey sweater.") if scenes_data else "Protagonist"
        
        lines = [
            f"=== 🎬 CHARACTER-LOCKED HORROR PROMPTS FOR: {self.slug} ===",
            f"INSTRUCTIONS FOR BING / LEONARDO / MIDJOURNEY:",
            f"1. Generate Image 1 first to establish your Protagonist reference.",
            f"2. For all subsequent scenes, copy the prompt below which includes the Character Reference Lock.",
            f"3. Save/rename each generated image as scene_01.png, scene_02.png... into the images/ folder.",
            "=" * 60,
            f"\n[CHARACTER BIBLE]:\n{char_bible}\n",
            "=" * 60 + "\n"
        ]
        
        for scene in scenes_data:
            s_num = scene.get("scene_number", 1)
            prompt = scene.get("image_prompt", "")
            cam = scene.get("camera_angle", "")
            mood = scene.get("mood", "")
            narr = scene.get("narration_text", "")
            sfx = scene.get("sfx_cue", "none")
            
            lines.append(f"--- 📍 SCENE {s_num:02d} ---")
            lines.append(f"Voiceover (Hindi): {narr}")
            lines.append(f"Camera: {cam} | Mood: {mood} | SFX: {sfx}")
            lines.append(f"Expected Filename: scene_{s_num:02d}.png")
            lines.append("Copy-Paste Prompt:")
            lines.append(f"{prompt}, [Character Reference Lock: Keep exact same face, jawline, messy dark hair, and charcoal canvas jacket as Reference Character Image 1], photorealistic horror film still, 8k resolution, cinematic lighting, 16:9\n")
            lines.append("-" * 50 + "\n")
        
        self.prompts_export_file.write_text("\n".join(lines), encoding="utf-8")

    def load_scenes(self) -> List[Dict[str, Any]]:
        """Loads scene breakdown from scenes.json."""
        if not self.scenes_file.exists():
            return []
        try:
            return json.loads(self.scenes_file.read_text(encoding="utf-8"))
        except Exception as e:
            logger.error(f"Failed to load scenes: {e}")
            return []

    def get_scene_image_path(self, scene_number: int) -> Optional[Path]:
        """Finds the image file for a scene (checks png, jpg, webp)."""
        candidates = [
            self.images_dir / f"scene_{scene_number:02d}.png",
            self.images_dir / f"scene_{scene_number:02d}.jpg",
            self.images_dir / f"scene_{scene_number:02d}.jpeg",
            self.images_dir / f"scene_{scene_number}.png",
            self.images_dir / f"scene_{scene_number}.jpg",
        ]
        for p in candidates:
            if p.exists():
                return p
        return None

    def get_scene_audio_path(self, scene_number: int) -> Path:
        """Standardized audio path for a scene."""
        return self.audio_dir / f"scene_{scene_number:02d}.mp3"

    def list_all_projects() -> List[str]:
        """Lists existing project directory names."""
        if not PROJECTS_DIR.exists():
            return []
        return [p.name for p in PROJECTS_DIR.iterdir() if p.is_dir()]
