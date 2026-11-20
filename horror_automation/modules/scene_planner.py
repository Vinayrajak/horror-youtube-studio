"""
Scene Planner Module.
Defines Pydantic schemas for structured 4-5 minute horror stories,
30-40 dynamic visual scenes, character consistency, and sound effects.
"""

from typing import List, Optional
from pydantic import BaseModel, Field

class Scene(BaseModel):
    scene_number: int = Field(description="Sequential number of the scene starting at 1 (1 to 35-40)")
    narration_text: str = Field(description="Short, impactful spoken narration script for this visual shot (12-25 words, ~6 to 10 seconds of speech)")
    image_prompt: str = Field(
        description="Extremely detailed cinematic, photorealistic horror image generation prompt in English (8k resolution, eerie lighting, specific character clothing, camera angle, atmospheric fog, photorealistic film still, 16:9)"
    )
    character_description: str = Field(
        description="Explicit physical description of recurring character(s) (e.g. 'Mark: 29yo man, sharp jaw, light stubble, disheveled dark hair, wearing a worn charcoal canvas jacket over black sweater'). Must match the Character Bible exactly."
    )
    environment_description: str = Field(
        description="Detailed description of the location, textures, architecture, background props"
    )
    lighting: str = Field(
        description="Lighting style (e.g. volumetric moonlight, harsh flashlight beam, candle flicker, deep pitch shadows)"
    )
    camera_angle: str = Field(
        description="Camera composition (e.g. extreme close-up, Dutch tilt, low angle tracking shot, wide establishing shot, over-the-shoulder)"
    )
    mood: str = Field(
        description="Atmospheric mood (e.g. creeping dread, claustrophobic panic, sudden shock, eerie stillness)"
    )
    estimated_duration_sec: float = Field(
        default=7.5,
        description="Estimated spoken duration in seconds based on narration word count"
    )
    sfx_cue: Optional[str] = Field(
        default="none",
        description="Specific horror sound effect trigger: 'heartbeat', 'door_creak', 'thunder', 'whisper', 'heavy_breath', 'clock_tick', 'sudden_thud', 'wind_howl', 'suspense_riser', or 'none'"
    )

class StoryProjectData(BaseModel):
    title: str = Field(description="Catchy, high-CTR YouTube horror story title")
    short_description: str = Field(description="Engaging YouTube video description with hook, summary, and timestamps")
    tags: List[str] = Field(description="Relevant YouTube SEO tags for horror community")
    full_script: str = Field(description="The complete 550-750 word cohesive horror narration script for a 4 to 5 minute video")
    character_bible: str = Field(description="Anchor character reference sheet defining exact physical appearance, facial features, age, and signature clothing to ensure 100% visual consistency across all scenes")
    scenes: List[Scene] = Field(description="List of 30 to 40 chronological visual scenes dividing the entire story")
