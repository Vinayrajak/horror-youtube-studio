"""
Configuration module for the Horror Story Video Automation System.
Loads settings from .env and provides sensible defaults.
"""

import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env from horror_automation or root directory
ROOT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = ROOT_DIR.parent

dotenv_path = ROOT_DIR / ".env"
if not dotenv_path.exists():
    dotenv_path = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path)

# Directories
MODULES_DIR = ROOT_DIR / "modules"
ASSETS_DIR = ROOT_DIR / "assets"
MUSIC_DIR = ASSETS_DIR / "music"
SFX_DIR = ASSETS_DIR / "sound_effects"
FONTS_DIR = ASSETS_DIR / "fonts"
PROJECTS_DIR = ROOT_DIR / "projects"

# Ensure essential directories exist
for path in [MUSIC_DIR, SFX_DIR, FONTS_DIR, PROJECTS_DIR]:
    path.mkdir(parents=True, exist_ok=True)

# API Keys & Credentials
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb")  # George (allowed on Free tier)

# TTS Settings
# Free edge-tts fallback voice (natural male Hindi narrator voice)
FALLBACK_TTS_VOICE = os.getenv("FALLBACK_TTS_VOICE", "hi-IN-MadhurNeural")
MAX_FREE_ELEVENLABS_CHARS = 10000

# Gemini Settings
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Image Provider Settings ('pollinations' or 'local')
IMAGE_PROVIDER = os.getenv("IMAGE_PROVIDER", "pollinations")
POLLINATIONS_MODEL = os.getenv("POLLINATIONS_MODEL", "turbo")

# Video Settings
VIDEO_WIDTH = 1920
VIDEO_HEIGHT = 1080
VIDEO_FPS = 30
VIDEO_CODEC = "libx264"
AUDIO_CODEC = "aac"
AUDIO_BITRATE = "192k"

# Ken Burns Motion Settings
KEN_BURNS_ZOOM_RATIO = 1.15  # 15% slow zoom
FADE_TRANSITION_DURATION = 0.6  # 0.6 second crossfade between scenes

# Volume levels (Voiceover is dominant, ambience is subtle)
VOICE_VOLUME = 1.0
BGM_VOLUME = 0.15  # -16dB relative ambience
