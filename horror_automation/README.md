# AI Horror Story YouTube Video Generator

An automated, local, cinematic horror story video generator for Windows.

## Features

- **Story & Scene Generation**: Original 3–5 min suspenseful horror stories (450–650 words) with 10–14 scenes using Gemini API (`gemini-2.5-flash`), with character consistency tracking.
- **Image Generation & Import**:
  - **Pollinations AI Provider**: 100% Free AI image generation (Flux / SDXL), zero API key needed.
  - **Local Folder Import**: Direct folder drop for Bing Image Creator, Leonardo, Midjourney, or local SD.
  - **Prompt Export**: One-click prompt exporter file (`image_prompts.txt`).
- **Narration Engine**:
  - **ElevenLabs API**: Secure integration with character balance tracking to protect free monthly quotas.
  - **Edge-TTS Neural Voice**: 100% Free, zero-cost fallback narrator (`en-US-ChristopherNeural` deep horror narrator voice).
- **Cinematic FFmpeg Video Engine**:
  - Dynamic Ken Burns animations: slow zoom-in, zoom-out, pan-left, and pan-right.
  - Procedural atmospheric horror drone ambience with volume ducking under speech.
  - Synchronized SRT subtitle export and burned-in subtitle overlay.
  - 1080p 30fps H.264 / AAC MP4 output ready for YouTube review and upload.
- **Streamlit Web Dashboard**: Dark-themed UI with scene-by-scene editing, image previews, audio players, and rendering progress.

---

## Quick Start

### 1. Configure API Keys
Edit `horror_automation/.env` (or copy from `.env.example`):
```env
GEMINI_API_KEY=your_gemini_api_key_here
ELEVENLABS_API_KEY=your_elevenlabs_key_here
ELEVENLABS_VOICE_ID=21m00Tcm4TlvDq8ikWAM
```
*(If keys are not configured, the app automatically runs in free fallback mode using Edge-TTS and offline demo scripts).*

### 2. Launch the Dashboard
Run the batch launcher:
```cmd
run_studio.bat
```
Or run directly from PowerShell / Terminal:
```powershell
.\venv\Scripts\streamlit.exe run horror_automation\app.py
```

---

## Workflow

1. **Tab 1: Story Script**: Enter your topic (e.g. *The Abandoned Lighthouse on Raven Cliff*), pick a category, and click **Generate Horror Story**.
2. **Tab 2: Scene Breakdown**: Review the 10–14 scenes, character descriptions, and lighting. Edit narration or prompts, or regenerate individual scenes.
3. **Tab 3: Images & Visuals**: Click **Generate All Missing Images** (using free Pollinations AI) or export prompts to generate images externally and place them in `projects/<project>/images/scene_01.png`.
4. **Tab 4: Audio & Ambience**: Click **Generate Full Voiceover Narration**. The system synthesizes speech for each scene, stitches the master narration, and mixes the background horror ambience.
5. **Tab 5: Video Studio**: Click **Render Final 1080p MP4 Video**. FFmpeg applies the Ken Burns zoom/pan animation to each scene, synchronizes the subtitles, and produces the final MP4.
