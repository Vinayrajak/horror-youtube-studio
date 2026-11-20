"""
AI Horror Story YouTube Video Generator - Streamlit Dashboard
Autonomous 4-5 minute horror video production in HINDI,
with 30-40 visual scenes, character consistency, horror sound effects,
ElevenLabs Hindi narration, scene-by-scene custom image uploading,
and YouTube Direct Automated Publisher Studio.
"""

import os
import re
import shutil
import subprocess
import urllib.parse
import datetime
from pathlib import Path
import streamlit as st

from horror_automation.config import (
    GEMINI_API_KEY,
    ELEVENLABS_API_KEY,
    ELEVENLABS_VOICE_ID,
    PROJECTS_DIR,
    MUSIC_DIR,
    SFX_DIR,
    FALLBACK_TTS_VOICE,
    ROOT_DIR
)
from horror_automation.modules.story_generator import (
    generate_horror_project,
    regenerate_single_scene,
    HORROR_CATEGORIES
)
from horror_automation.modules.scene_planner import Scene, StoryProjectData
from horror_automation.modules.image_generator import (
    ImageManager,
    PollinationsProvider,
    LocalFolderProvider,
    create_cinematic_scene_visual
)
from horror_automation.modules.voice_generator import (
    VoiceManager,
    ElevenLabsVoiceProvider,
    EdgeTTSVoiceProvider
)
from horror_automation.modules.audio_manager import AudioManager
from horror_automation.modules.subtitle_generator import SubtitleGenerator
from horror_automation.modules.video_editor import VideoEditor
from horror_automation.modules.youtube_uploader import (
    YouTubeUploader, 
    generate_youtube_seo_description,
    generate_youtube_seo_title
)
from horror_automation.modules.agents import MultiAgentProductionTeam
from horror_automation.utils.file_manager import ProjectManager
from horror_automation.utils.validators import check_ffmpeg, get_media_duration, validate_image_file

# Page Configuration
st.set_page_config(
    page_title="AI Horror Story YouTube Studio",
    page_icon="💀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Dark Cinematic Styling with Glowing Crimson Accents
st.markdown("""
<style>
    .main { background-color: #0b0c10; color: #c5c6c7; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
    h1, h2, h3 { color: #e50914 !important; font-weight: 700; }
    
    /* Universal Dropdown & Selectbox Cursor Fix */
    div[data-baseweb="select"], div[data-baseweb="select"] *, 
    .stSelectbox, .stSelectbox *, 
    div[data-baseweb="popover"], div[data-baseweb="popover"] *, 
    select, option, input[type="date"], input[type="time"] {
        cursor: pointer !important;
    }

    .stButton>button {
        background-color: #1f2833;
        color: #66fcf1;
        border: 1px solid #45a29e;
        border-radius: 6px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #45a29e;
        color: #0b0c10;
        border: 1px solid #66fcf1;
        box-shadow: 0 0 12px rgba(102, 252, 241, 0.4);
    }
    .approve-btn>button {
        background: linear-gradient(135deg, #1b4332 0%, #2d6a4f 100%) !important;
        color: #ffffff !important;
        border: 2px solid #52b788 !important;
        font-size: 1.18em !important;
        padding: 14px 26px !important;
        border-radius: 8px !important;
        font-weight: bold;
        box-shadow: 0 0 15px rgba(82, 183, 136, 0.35);
    }
    .approve-btn>button:hover {
        background: linear-gradient(135deg, #2d6a4f 0%, #40916c 100%) !important;
        box-shadow: 0 0 22px rgba(82, 183, 136, 0.6);
        border: 2px solid #74c69d !important;
    }
    .yt-btn>button {
        background: linear-gradient(135deg, #8b0000 0%, #e50914 100%) !important;
        color: #ffffff !important;
        border: 2px solid #ff4d4d !important;
        font-size: 1.15em !important;
        padding: 12px 24px !important;
        border-radius: 8px !important;
        font-weight: bold;
        box-shadow: 0 0 15px rgba(229, 9, 20, 0.4);
    }
    .yt-btn>button:hover {
        background: linear-gradient(135deg, #b30000 0%, #ff1a1a 100%) !important;
        box-shadow: 0 0 25px rgba(229, 9, 20, 0.7);
    }
    .regen-btn>button {
        background-color: #3d1414 !important;
        color: #ffcccc !important;
        border: 1px solid #e50914 !important;
        font-weight: bold;
    }
    .metric-card {
        background: #141720;
        border-left: 4px solid #e50914;
        padding: 16px 22px;
        border-radius: 8px;
        margin-bottom: 16px;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.5);
    }
    .scene-upload-card {
        background: #12151d;
        border: 1px solid #232936;
        border-radius: 8px;
        padding: 16px;
        margin-bottom: 16px;
    }
    .yt-card {
        background: #11131a;
        border: 1px solid #333948;
        border-radius: 10px;
        padding: 18px;
        margin-bottom: 16px;
    }
    .agent-card {
        background: #12151f;
        border: 1px solid #283044;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 12px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.4);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    .agent-card:hover {
        border-color: #66fcf1;
        transform: translateY(-2px);
    }
    .badge-approved {
        background: #1b4332;
        color: #74c69d;
        padding: 3px 9px;
        border-radius: 12px;
        font-size: 0.8em;
        font-weight: bold;
        border: 1px solid #52b788;
    }
    .badge-active {
        background: #1c2738;
        color: #66fcf1;
        padding: 3px 9px;
        border-radius: 12px;
        font-size: 0.8em;
        font-weight: bold;
        border: 1px solid #45a29e;
    }
    .project-card {
        background: #131722;
        border: 1px solid #2b3345;
        border-radius: 10px;
        padding: 16px;
        margin-bottom: 16px;
        box-shadow: 0 4px 14px rgba(0,0,0,0.4);
    }
    .project-card:hover {
        border-color: #e50914;
    }
</style>
""", unsafe_allow_html=True)

# ----------------- SIDEBAR -----------------
st.sidebar.title("💀 Horror Automation Studio")

# Hardware & Engine Checks
ffmpeg_info = check_ffmpeg()
if ffmpeg_info.get("available"):
    st.sidebar.caption("🟢 FFmpeg Engine: Active")
else:
    st.sidebar.error("🔴 FFmpeg Not Found! Please check system PATH.")

# Project Selection
existing_projects = ProjectManager.list_all_projects()
default_idx = existing_projects.index("horror_story_project_1") + 1 if "horror_story_project_1" in existing_projects else 0

project_choice = st.sidebar.selectbox(
    "Select or Create Project",
    ["+ New Project"] + existing_projects,
    index=default_idx
)

if project_choice == "+ New Project":
    new_name = st.sidebar.text_input("New Project Name", value="Horror Story Project 1")
    current_slug = new_name
else:
    current_slug = project_choice

pm = ProjectManager(current_slug)

st.sidebar.divider()
st.sidebar.subheader("🎙 Narration Engine (Hindi)")
tts_mode = st.sidebar.radio(
    "Voice Provider",
    ["ElevenLabs API (Multilingual Hindi)", "Edge-TTS (100% Free / hi-IN-MadhurNeural)"],
    index=0
)

custom_gemini_key = st.sidebar.text_input(
    "Gemini API Key (Optional)",
    value=GEMINI_API_KEY,
    type="password",
    help="Free tier Gemini key from Google AI Studio"
)

if "ElevenLabs" in tts_mode:
    custom_el_key = st.sidebar.text_input(
        "ElevenLabs API Key",
        value=ELEVENLABS_API_KEY,
        type="password"
    )
    custom_el_voice = st.sidebar.text_input(
        "ElevenLabs Voice ID",
        value=ELEVENLABS_VOICE_ID or "JBFqnCBsd6RMkjVDRZzb",
        help="Default 'JBFqnCBsd6RMkjVDRZzb' (George) is authorized for Free tier and speaks fluent Hindi"
    )
    voice_prov = ElevenLabsVoiceProvider(api_key=custom_el_key, voice_id=custom_el_voice)
    credits_info = voice_prov.get_remaining_credits()
    st.sidebar.success(f"Status: {credits_info.get('status')}")
else:
    voice_prov = EdgeTTSVoiceProvider(voice="hi-IN-MadhurNeural")
    st.sidebar.info("Free Natural Hindi Horror Voice (hi-IN-MadhurNeural)")

st.sidebar.divider()
st.sidebar.subheader("🎨 Image Engine")
img_provider_choice = st.sidebar.selectbox(
    "Image Provider",
    ["Cinematic Scene Composer + Pollinations", "Local Folder Import"],
    index=0
)
if "Pollinations" in img_provider_choice:
    img_prov = PollinationsProvider(model="turbo")
else:
    img_prov = LocalFolderProvider()

burn_subtitles_toggle = st.sidebar.checkbox("Burn Subtitles into Video", value=True)

# ----------------- MAIN STUDIO -----------------
st.title("🎬 AI Horror Video Studio (Hindi)")
st.caption(f"Active Project: **{pm.slug}** | Target: **4–5 Min Hindi Narration (30+ Visual Scenes) + Creepy SFX/BGM + YouTube Auto-Publish**")

# Load existing project data
existing_meta = pm.load_script()
existing_scenes = pm.load_scenes()

# ----------------- MULTI-AGENT PRODUCTION TEAM & OVERSEER -----------------
agent_team = MultiAgentProductionTeam()
script_txt = pm.script_file.read_text(encoding="utf-8") if pm.script_file.exists() else ""
audit_result = agent_team.run_pre_production_audit({
    "title": existing_meta.get("title", pm.slug),
    "full_script": script_txt,
    "scenes": existing_scenes,
    "character_bible": existing_scenes[0].get("character_description", "") if existing_scenes else ""
})

with st.expander(f"🤖 Autonomous Production Team & Quality Overseer — Quality Score: {audit_result['score']}/100 ({audit_result['status']})", expanded=False):
    st.caption("Specialized autonomous AI agents manage narrative pacing, cinematic framing, horror sound design, and broadcast quality assurance.")
    
    ag_cols = st.columns(4)
    for i, ag in enumerate(audit_result["agents"]):
        with ag_cols[i]:
            badge_class = "badge-approved" if ("Approved" in ag["status"] or "Passed" in ag["status"]) else "badge-active"
            st.markdown(f"""
            <div class="agent-card">
                <div style="font-size: 1.6em; margin-bottom: 4px;">{ag['avatar']}</div>
                <div style="font-weight: 700; color: #66fcf1; font-size: 1.0em;">{ag['name']}</div>
                <div style="font-size: 0.82em; color: #e50914; font-weight: 600; margin-bottom: 6px;">{ag['role']}</div>
                <div style="margin-bottom: 8px;"><span class="{badge_class}">{ag['status']}</span></div>
                <p style="font-size: 0.76em; color: #a0aec0; margin-bottom: 6px;"><em>{ag['specialty']}</em></p>
                <div style="background:#0a0d14; padding:6px 8px; border-radius:6px; font-size:0.75em; color:#cbd5e0; border-left:2px solid #66fcf1;">
                    {ag['log']}
                </div>
            </div>
            """, unsafe_allow_html=True)
            
    st.markdown("**Executive Quality Inspector Audit Checklist:**")
    for check_item in audit_result.get("checklist", []):
        st.markdown(f"- {check_item}")

tab_approval, tab_story, tab_visuals, tab_media, tab_youtube, tab_scenes, tab_recent = st.tabs([
    "🚀 1-Click Studio & Review",
    "📝 Full Hindi Script",
    "🖼️ Scene Visuals & Fast Upload",
    "🔊 Sound & Media Assets Studio",
    "📺 YouTube Auto-Publish & Scheduler",
    "🎭 Scene Breakdown & Prompts",
    "📁 Recent Works & Projects"
])

# ----------------- TAB 1: 1-CLICK PRODUCTION & APPROVAL -----------------
with tab_approval:
    st.subheader("Step 1: Define Story Premise & Generate Hindi Horror Script")
    
    col_t1, col_t2 = st.columns([2, 1])
    with col_t1:
        story_topic = st.text_input(
            "Horror Topic / Premise",
            value="काली पहाड़ी पर स्थित पुरानी हवेली का वह भयानक कमरा जहां रात 3:15 बजे कटा हुआ फोन बजता है"
        )
        char_guidance = st.text_input(
            "Protagonist Guidance",
            value="Mark: 29yo paranormal researcher, light stubble, sharp jaw, wearing a dark charcoal canvas jacket"
        )
    with col_t2:
        story_cat = st.selectbox("Category", HORROR_CATEGORIES, index=0)
        target_len = st.selectbox("Target Duration", ["4 to 5 Minutes (~30-38 Scenes)"], index=0)

    btn_col1, btn_col2 = st.columns([1, 1])
    with btn_col1:
        if st.button("🔮 Generate 4–5 Min Hindi Horror Story & 30+ Scenes", use_container_width=True):
            with st.spinner("Writing 4-5 minute Hindi horror story with 30+ scenes and character bible..."):
                project_data = generate_horror_project(
                    topic=story_topic,
                    category=story_cat,
                    custom_character=char_guidance,
                    api_key=custom_gemini_key
                )
                pm.save_script(
                    title=project_data.title,
                    script_text=project_data.full_script,
                    description=project_data.short_description,
                    tags=project_data.tags
                )
                pm.save_scenes([s.model_dump() for s in project_data.scenes])
                st.success(f"Generated: '{project_data.title}' with {len(project_data.scenes)} scenes!")
                st.rerun()

    if existing_scenes and pm.script_file.exists():
        st.divider()
        st.subheader("Step 2: Review Hindi Script & Character Continuity")
        
        meta = pm.load_script()
        st.markdown(f"""
        <div class="metric-card">
            <h3 style="margin-top:0; color:#66fcf1 !important;">{meta.get('title', 'Horror Story')}</h3>
            <p><strong>Estimated Duration:</strong> 4.5 Minutes | <strong>Total Scenes:</strong> {len(existing_scenes)} Scenes</p>
            <p><strong>Character Bible:</strong> {existing_scenes[0].get('character_description', 'Protagonist defined across all visual scenes.')}</p>
        </div>
        """, unsafe_allow_html=True)

        with st.expander("📖 Read Full Hindi Narration Script (Click to expand/edit)", expanded=True):
            script_content = pm.script_file.read_text(encoding="utf-8")
            edited_script = st.text_area("Narration Script (Hindi)", value=script_content, height=180)
            if st.button("Save Script Modifications"):
                pm.script_file.write_text(edited_script, encoding="utf-8")
                st.success("Hindi script updated!")

        st.divider()
        st.subheader("Step 3: Decision — Regenerate or Approve & Render?")

        dec_col1, dec_col2 = st.columns([1, 2])
        
        with dec_col1:
            st.write("❌ **Script pasand nahi aaya?**")
            regen_instruction = st.text_input("Revision guidance (optional):", placeholder="e.g. Ending aur darawana banao")
            with st.container():
                st.markdown('<div class="regen-btn">', unsafe_allow_html=True)
                if st.button("🔄 Regenerate Entire Story", use_container_width=True):
                    with st.spinner("Generating fresh, original horror story..."):
                        p_topic = f"{story_topic}. Guidance: {regen_instruction}" if regen_instruction else story_topic
                        project_data = generate_horror_project(
                            topic=p_topic,
                            category=story_cat,
                            custom_character=char_guidance,
                            api_key=custom_gemini_key
                        )
                        pm.save_script(
                            title=project_data.title,
                            script_text=project_data.full_script,
                            description=project_data.short_description,
                            tags=project_data.tags
                        )
                        pm.save_scenes([s.model_dump() for s in project_data.scenes])
                        # Remove old audio and images so fresh generation occurs
                        for f in pm.audio_dir.glob("*.mp3"):
                            f.unlink(missing_ok=True)
                        for f in pm.images_dir.glob("*.*"):
                            f.unlink(missing_ok=True)
                        st.success("Fresh horror story generated!")
                        st.rerun()
                st.markdown('</div>', unsafe_allow_html=True)

        with dec_col2:
            st.write("✅ **Script se satisfied hain?**")
            st.caption("Clicking below will autonomously: (1) Synthesize Hindi VO with ElevenLabs, (2) Generate 30+ 16:9 images, (3) Mix horror SFX & creepy music, (4) Sync subtitles, (5) Render 1080p MP4 without black border cuts.")
            
            with st.container():
                st.markdown('<div class="approve-btn">', unsafe_allow_html=True)
                approve_and_render = st.button("🎬 APPROVE SCRIPT & AUTO-GENERATE FULL VIDEO (1-CLICK)", use_container_width=True)
                st.markdown('</div>', unsafe_allow_html=True)

        if approve_and_render:
            st.divider()
            st.subheader("⚙️ Automated Video Production in Progress...")
            main_progress = st.progress(0.0)
            status_text = st.empty()

            try:
                # 1. Voice Narration (Hindi)
                status_text.markdown("### 🎙 Step 1/5: Synthesizing Hindi Voiceover Narration...")
                vm = VoiceManager(pm, voice_provider=voice_prov)
                v_res = vm.batch_generate_narration(existing_scenes, overwrite=False)
                main_progress.progress(0.20)
                st.write(f"✓ Hindi voice synthesized: {v_res['success']} scenes ({v_res['total_duration']:.1f}s total spoken length)")

                # 2. Images Generation
                status_text.markdown(f"### 🎨 Step 2/5: Generating/Verifying {len(existing_scenes)} Cinematic Horror Images...")
                img_mgr = ImageManager(pm, provider=img_prov)
                img_res = img_mgr.batch_generate_images(existing_scenes)
                main_progress.progress(0.50)
                st.write(f"✓ Images ready: {img_res['success']} generated, {img_res['skipped']} cached.")

                # 3. Audio & SFX Mixing
                status_text.markdown("### 🔊 Step 3/5: Mixing Voice + Creepy BGM + Timed Horror SFX (Phone Ringing, Door Creak, Heartbeat)...")
                am = AudioManager()
                bgm_track = am.ensure_default_horror_ambience()
                master_voice_path = pm.audio_dir / "voice_master.mp3"
                scene_audio_files = [pm.get_scene_audio_path(s["scene_number"]) for s in existing_scenes]
                am.concatenate_scene_audios(scene_audio_files, master_voice_path)

                final_mixed_path = pm.audio_dir / "final_mix.mp3"
                durations = {s["scene_number"]: get_media_duration(pm.get_scene_audio_path(s["scene_number"])) for s in existing_scenes}
                am.mix_master_audio(
                    voice_path=master_voice_path,
                    bgm_path=bgm_track,
                    output_mixed_path=final_mixed_path,
                    scenes=existing_scenes,
                    scene_durations=durations
                )
                main_progress.progress(0.70)
                st.write("✓ Audio master mixed with full loudness and timed horror sound effects.")

                # 4. Subtitles
                status_text.markdown("### 📝 Step 4/5: Generating Synchronized Subtitles...")
                sub_srt = pm.subtitles_dir / "subtitles.srt"
                SubtitleGenerator.generate_srt(existing_scenes, sub_srt, durations)
                main_progress.progress(0.80)
                st.write("✓ Synchronized subtitles generated.")

                # 5. FFmpeg Video Render
                status_text.markdown("### 🎥 Step 5/5: Rendering 1080p MP4 Video with Safe-Zoom Ken Burns Motion...")
                ve = VideoEditor(pm)
                out_video = pm.output_dir / f"{pm.slug}_final.mp4"
                
                def video_prog_cb(cur, total, msg):
                    status_text.markdown(f"### 🎥 Step 5/5: {msg}")
                    pct = 0.80 + (cur / total) * 0.20
                    main_progress.progress(min(0.99, pct))

                ok, msg = ve.render_full_video(
                    scenes=existing_scenes,
                    mixed_audio_path=final_mixed_path,
                    subtitle_path=sub_srt,
                    output_video_path=out_video,
                    burn_subtitles=burn_subtitles_toggle,
                    progress_callback=video_prog_cb
                )
                main_progress.progress(1.0)

                if ok:
                    st.balloons()
                    st.success(f"🎉 Complete 1080p Horror Video rendered successfully! ({get_media_duration(out_video):.1f}s)")
                    st.rerun()
                else:
                    st.error(f"Video rendering failed: {msg}")

            except Exception as e:
                st.error(f"Production pipeline error: {e}")

        # Show Output Video if exists
        final_mp4 = pm.output_dir / f"{pm.slug}_final.mp4"
        if final_mp4.exists():
            st.divider()
            st.subheader("📺 Final Rendered 1080p Horror Video (Ready for YouTube)")
            
            c_vid1, c_vid2 = st.columns([3, 1])
            with c_vid1:
                st.video(str(final_mp4))
            with c_vid2:
                dur_sec = get_media_duration(final_mp4)
                size_mb = final_mp4.stat().st_size / (1024 * 1024)
                st.markdown(f"""
                **Duration:** {dur_sec:.1f} seconds  
                **Resolution:** 1920x1080 Full HD  
                **File Size:** {size_mb:.1f} MB  
                **Audio:** Hindi Voiceover + Horror SFX  
                **Transitions:** Zero Black Edges  
                **Status:** Ready for YouTube
                """)
                
                with open(final_mp4, "rb") as vf:
                    st.download_button(
                        label="⬇️ Download Final 1080p MP4",
                        data=vf,
                        file_name=f"{pm.slug}_youtube.mp4",
                        mime="video/mp4",
                        use_container_width=True
                    )
                
                if st.button("📁 Open Project Folder in Windows", use_container_width=True):
                    subprocess.Popen(f'explorer "{pm.project_dir}"')

# ----------------- TAB 2: FULL HINDI SCRIPT -----------------
with tab_story:
    st.subheader("Story Metadata & Protagonist Bible")
    if pm.script_file.exists():
        meta = pm.load_script()
        st.write(f"**Title:** {meta.get('title', '')}")
        st.write(f"**Description:** {meta.get('description', '')}")
        st.write(f"**YouTube Tags:** {', '.join(meta.get('tags', []))}")
        st.write(f"**Script File Location:** `{pm.script_file}`")

# ----------------- TAB 3: SCENE VISUALS & IMAGE UPLOAD STUDIO -----------------
with tab_visuals:
    st.subheader("🖼️ Scene Visuals & Fast Image Upload Studio")
    st.caption("Inspect scenes, copy Character-Locked prompts for external AI generators, and upload images instantly without lag.")
    
    if not existing_scenes:
        st.info("No scenes available. Generate a story in Tab 1 first.")
    else:
        # Top Action Bar
        col_act1, col_act2, col_act3, col_act4 = st.columns([1, 1, 1, 1])
        
        with col_act1:
            if pm.prompts_export_file.exists():
                prompts_txt = pm.prompts_export_file.read_text(encoding="utf-8")
                st.download_button(
                    "📥 Download All Prompts (.txt)",
                    data=prompts_txt,
                    file_name=f"{pm.slug}_character_locked_prompts.txt",
                    mime="text/plain",
                    use_container_width=True
                )

        with col_act2:
            if st.button("📁 Open Images Folder (Windows)", use_container_width=True):
                subprocess.Popen(f'explorer "{pm.images_dir}"')

        with col_act3:
            if st.button("🔄 Sync & Refresh Images", use_container_width=True):
                st.success("Synced images from disk!")
                st.rerun()

        with col_act4:
            if st.button("🎬 Re-render Video with Images", use_container_width=True):
                mixed_audio_path = pm.audio_dir / "final_mix.mp3"
                if not mixed_audio_path.exists():
                    st.error("Please generate audio in Tab 1 first.")
                else:
                    ve = VideoEditor(pm)
                    out_video = pm.output_dir / f"{pm.slug}_final.mp4"
                    sub_srt = pm.subtitles_dir / "subtitles.srt"
                    with st.spinner("Rendering video with your updated images..."):
                        ok, msg = ve.render_full_video(
                            scenes=existing_scenes,
                            mixed_audio_path=mixed_audio_path,
                            subtitle_path=sub_srt,
                            output_video_path=out_video,
                            burn_subtitles=burn_subtitles_toggle
                        )
                        if ok:
                            st.success("Video re-rendered successfully!")
                            st.rerun()
                        else:
                            st.error(f"Render failed: {msg}")

        st.divider()

        # ⚡ Fast Bulk Image Upload Zone
        st.markdown("### ⚡ Bulk Image Uploader (Instant / 0 Lag)")
        st.caption("You can select or drop multiple images at once (e.g. `scene_01.png`, `scene_02.jpg`, or `1.png`, `2.jpg`). They will be auto-matched to their scenes instantly!")
        
        import re
        bulk_files = st.file_uploader(
            "Drop multiple scene images here at once",
            type=["png", "jpg", "jpeg", "webp"],
            accept_multiple_files=True,
            key="bulk_img_drop"
        )
        if bulk_files:
            saved_count = 0
            for bf in bulk_files:
                match = re.search(r'\d+', bf.name)
                if match:
                    s_num = int(match.group())
                    target_file = pm.images_dir / f"scene_{s_num:02d}.png"
                    target_file.write_bytes(bf.read())
                    saved_count += 1
            if saved_count > 0:
                st.success(f"✓ Successfully saved {saved_count} scene images instantly!")
                st.rerun()

        st.divider()

        # Fast Scene Inspector with Character-Locked Prompts
        st.markdown("### 🔍 Scene Inspector & Prompt Copy")
        
        char_bible_text = existing_scenes[0].get("character_description", "Mark: 29yo man, dark disheveled hair, light stubble, sharp jawline, wearing a worn charcoal canvas jacket over dark grey sweater.")
        
        scene_titles = [f"Scene {s.get('scene_number', i+1):02d}: {s.get('narration_text', '')[:35]}..." for i, s in enumerate(existing_scenes)]
        selected_idx = st.selectbox("Choose Scene to Inspect & Upload:", range(len(existing_scenes)), format_func=lambda x: scene_titles[x])
        
        cur_scene = existing_scenes[selected_idx]
        s_num = cur_scene.get("scene_number", selected_idx + 1)
        img_path = pm.get_scene_image_path(s_num)
        has_img = img_path and img_path.exists()
        
        c_insp1, c_insp2 = st.columns([1.2, 2.0])
        with c_insp1:
            st.markdown(f"#### Scene {s_num:02d} Visual")
            if has_img:
                st.image(str(img_path), caption=f"Scene {s_num} Visual Frame", use_container_width=True)
            else:
                st.warning("No image yet.")
                if st.button(f"Generate System Frame #{s_num}", key=f"insp_gen_{s_num}"):
                    target_p = pm.images_dir / f"scene_{s_num:02d}.png"
                    create_cinematic_scene_visual(cur_scene.get("image_prompt", ""), target_p, s_num, cur_scene)
                    st.success("Frame generated!")
                    st.rerun()

            st.write("📤 **Upload Single Image for this Scene:**")
            single_up = st.file_uploader(f"Upload image for Scene {s_num}", type=["png", "jpg", "jpeg", "webp"], key=f"single_up_{s_num}")
            if single_up:
                target_img = pm.images_dir / f"scene_{s_num:02d}.png"
                target_img.write_bytes(single_up.read())
                st.success(f"✓ Scene {s_num} image updated!")
                st.rerun()

        with c_insp2:
            st.write(f"**VO Line (Hindi):** {cur_scene.get('narration_text', '')}")
            st.write(f"**Camera Angle:** `{cur_scene.get('camera_angle', 'Cinema')}` | **Mood:** `{cur_scene.get('mood', 'Horror')}`")
            st.write(f"**SFX Trigger:** `{cur_scene.get('sfx_cue', 'none')}`")
            
            st.markdown("**📋 Copy Character-Locked Prompt (For Bing / Midjourney / Leonardo):**")
            locked_prompt = (
                f"{cur_scene.get('image_prompt', '')}, "
                f"[Character Reference Lock: Keep exact same face, jawline, dark messy hair, and charcoal canvas jacket as Reference Character in Image 1], "
                f"cinematic horror film still, 8k resolution, highly detailed, photorealistic, 16:9 aspect ratio"
            )
            st.code(locked_prompt, language="text")

        st.divider()

        # Visual Gallery Grid (Lightweight thumbnail preview of all scenes)
        with st.expander("👁️ View All 32 Scene Thumbnails Gallery", expanded=False):
            gallery_cols = st.columns(4)
            for idx, scene in enumerate(existing_scenes):
                sn = scene.get("scene_number", idx + 1)
                sp = pm.get_scene_image_path(sn)
                with gallery_cols[idx % 4]:
                    st.caption(f"Scene {sn:02d}")
                    if sp and sp.exists():
                        st.image(str(sp), use_container_width=True)
                    else:
                        st.caption("Missing")

# ----------------- TAB 4: SOUND & MEDIA ASSETS STUDIO -----------------
with tab_media:
    st.subheader("🔊 Audio, Voiceover & Sound Effects Studio")
    st.caption("Manage Hindi Voiceovers, upload custom scene narration, and access the persistent global horror sound effects library.")

    am = AudioManager()
    bgm_track = am.ensure_default_horror_ambience()
    all_sfx_dict = AudioManager.get_all_sfx_library()

    # ---------------- SECTION 1: VOICEOVER (VO) STUDIO ----------------
    st.markdown("### 🎙️ Hindi Voiceover (VO) Management & Custom Audio Upload")
    
    # Calculate audio stats for current project
    valid_audios = []
    total_audio_sec = 0.0
    for s in existing_scenes:
        sn = s.get("scene_number", 1)
        ap = pm.get_scene_audio_path(sn)
        if ap.exists() and ap.stat().st_size > 500:
            dur = get_media_duration(ap)
            valid_audios.append((sn, ap, dur))
            total_audio_sec += dur

    col_vostats1, col_vostats2 = st.columns([2, 1])
    with col_vostats1:
        st.markdown(f"""
        <div class="metric-card" style="border-left-color: #52b788; margin-bottom: 12px;">
            <h4 style="margin:0; color: #52b788 !important;">Project Voiceover Status</h4>
            <p style="margin: 4px 0 0 0; color: #c5c6c7;">
                Ready Scenes: <strong>{len(valid_audios)} of {len(existing_scenes)}</strong> &nbsp;|&nbsp; 
                Total Spoken Duration: <strong>{total_audio_sec:.1f}s (~{total_audio_sec/60:.1f} mins)</strong>
            </p>
        </div>
        """, unsafe_allow_html=True)
    with col_vostats2:
        if st.button("🔄 Sync & Re-build Master Voice Track", use_container_width=True):
            if valid_audios:
                sc_paths = [pm.get_scene_audio_path(s["scene_number"]) for s in existing_scenes]
                master_p = pm.audio_dir / "voice_master.mp3"
                ok_c, dur_c = am.concatenate_scene_audios(sc_paths, master_p)
                if ok_c:
                    st.success(f"Master voice track updated ({dur_c:.1f}s)!")
                    st.rerun()
            else:
                st.warning("No scene audio files found to concatenate.")

    # Master Track Player & Upload
    master_v_path = pm.audio_dir / "voice_master.mp3"
    col_m1, col_m2 = st.columns([1.2, 1.0])
    with col_m1:
        st.write("🎧 **Current Master Voiceover Track (Combined):**")
        if master_v_path.exists() and master_v_path.stat().st_size > 1000:
            st.audio(str(master_v_path))
            st.caption(f"Master Voiceover: {get_media_duration(master_v_path):.1f}s duration")
        else:
            st.info("No master voice track generated yet. Generate in Tab 1 or upload scene audios below.")

    with col_m2:
        st.write("📤 **Upload Pre-recorded Full Story Voiceover:**")
        up_master_vo = st.file_uploader(
            "Upload complete narration audio (.mp3 / .wav)", 
            type=["mp3", "wav"], 
            key="up_master_vo"
        )
        if up_master_vo:
            master_v_path.write_bytes(up_master_vo.read())
            st.success("✓ Master voiceover uploaded and saved! It will be used in final video mix.")
            st.rerun()

    st.divider()

    # Bulk Scene VO Uploader & Inspector
    st.markdown("#### 📁 Scene-by-Scene VO Upload & Fast Drop")
    st.caption("Aap apne banaye huye voiceover files directly yahan upload kar sakte hain. Upload karne ke baad woh turant niche listed ho jayenge.")

    c_upvo1, c_upvo2 = st.columns([1.5, 1.0])
    with c_upvo1:
        bulk_vo_files = st.file_uploader(
            "Drop multiple Scene VO files (e.g. scene_01.mp3, scene_02.mp3, 1.mp3...)",
            type=["mp3", "wav", "m4a"],
            accept_multiple_files=True,
            key="bulk_vo_upload"
        )
        if bulk_vo_files:
            saved_cnt = 0
            for b_file in bulk_vo_files:
                match = re.search(r'(\d+)', b_file.name)
                if match:
                    s_idx = int(match.group(1))
                    target_vo = pm.get_scene_audio_path(s_idx)
                    target_vo.write_bytes(b_file.read())
                    saved_cnt += 1
            if saved_cnt > 0:
                st.success(f"✓ Successfully imported {saved_cnt} scene voiceover files!")
                sc_paths = [pm.get_scene_audio_path(s["scene_number"]) for s in existing_scenes]
                am.concatenate_scene_audios(sc_paths, pm.audio_dir / "voice_master.mp3")
                st.rerun()

    with c_upvo2:
        if existing_scenes:
            scene_labels = [f"Scene {s.get('scene_number', i+1):02d}" for i, s in enumerate(existing_scenes)]
            chosen_sc_label = st.selectbox("Inspect / Replace Single Scene VO", scene_labels, key="single_vo_select")
            sc_num_target = int(chosen_sc_label.split()[1])
            single_vo_file = st.file_uploader(f"Upload VO for Scene {sc_num_target:02d}", type=["mp3", "wav"], key=f"single_vo_up_{sc_num_target}")
            if single_vo_file:
                target_vo_p = pm.get_scene_audio_path(sc_num_target)
                target_vo_p.write_bytes(single_vo_file.read())
                st.success(f"✓ Scene {sc_num_target:02d} voiceover updated!")
                sc_paths = [pm.get_scene_audio_path(s["scene_number"]) for s in existing_scenes]
                am.concatenate_scene_audios(sc_paths, pm.audio_dir / "voice_master.mp3")
                st.rerun()

    # Table / List of All Scene Voiceovers
    if existing_scenes:
        with st.expander("📋 View Complete List of All Scene Voiceovers (Audio Players)", expanded=False):
            st.caption("Live registry of all scenes with their spoken voiceover tracks:")
            for idx, scene in enumerate(existing_scenes):
                sn = scene.get("scene_number", idx + 1)
                sap = pm.get_scene_audio_path(sn)
                has_vo = sap.exists() and sap.stat().st_size > 500
                vo_dur = get_media_duration(sap) if has_vo else 0.0
                
                c_row1, c_row2, c_row3 = st.columns([1.5, 3.5, 2.5])
                with c_row1:
                    status_badge = "🟢 Ready" if has_vo else "⚪ Pending"
                    st.markdown(f"**Scene {sn:02d}** &nbsp; `{status_badge}`")
                    if has_vo:
                        st.caption(f"Duration: {vo_dur:.1f}s")
                with c_row2:
                    st.write(scene.get("narration_text", "")[:90] + ("..." if len(scene.get("narration_text", "")) > 90 else ""))
                with c_row3:
                    if has_vo:
                        st.audio(str(sap))
                    else:
                        st.caption("No audio synthesized yet")

    st.divider()

    # ---------------- SECTION 2: SOUND EFFECTS (SFX) & GLOBAL LIBRARY ----------------
    st.markdown("### 💀 Global Horror Sound Effects Library (Persistent for All Projects)")
    st.caption("Sound effects uploaded here are saved into the central global sound library and are instantly available across all current and future projects.")

    sfx_meta = {
        "phone_ringing": ("☎️", "Vintage Telephone Ringing", "Creepy rotary telephone bell ringing in silence"),
        "mobile_ringing": ("📱", "Creepy Mobile Ringtone", "Modern cellphone vibrating with eerie tone"),
        "heartbeat": ("💓", "Panic Heartbeat", "Muffled fast thumping heartbeat of terrified character"),
        "door_creak": ("🚪", "Antique Door Creak", "Slow chilling wooden door groaning open"),
        "metal_slam": ("🔒", "Heavy Metal Slam", "Heavy iron cell door slamming and deadbolt latching"),
        "sudden_thud": ("💥", "Sub-bass Jump Scare Impact", "Low-frequency terrifying cinematic hit"),
        "whisper": ("👥", "Ghostly Whispers", "Binaural supernatural voices in the dark"),
        "clock_tick": ("🕰️", "Tense Clock Ticking", "Antique clock ticking away remaining time"),
        "footsteps": ("👢", "Heavy Boot Steps", "Boots stepping on creaking dusty floorboards"),
        "violin_screech": ("🎻", "Horror Violin Screech", "High-pitched dramatic Psycho-style horror screech"),
        "suspense_riser": ("📈", "Suspense Tension Riser", "Rising pitch frequency building unbearable dread"),
        "wind_howl": ("💨", "Cemetery Wind Howl", "Cold eerie draft whistling through broken glass"),
        "heavy_breath": ("🫁", "Panic Breathing", "Choked terrified breathing in freezing air")
    }

    # Upload Custom SFX
    st.markdown("#### 📤 Upload New Sound Effects to Global Library")
    col_u1, col_u2 = st.columns([1.5, 1.0])
    with col_u1:
        uploaded_sfx_files = st.file_uploader(
            "Upload sound effect files (.mp3 / .wav) — File name becomes SFX trigger name", 
            type=["mp3", "wav", "ogg"], 
            accept_multiple_files=True,
            key="multi_sfx_upload"
        )
        if uploaded_sfx_files:
            added_count = 0
            for u_file in uploaded_sfx_files:
                base_name = re.sub(r'[^\w\s-]', '', Path(u_file.name).stem).strip().lower().replace(' ', '_')
                if base_name:
                    s_file = SFX_DIR / f"{base_name}.mp3"
                    s_file.write_bytes(u_file.read())
                    added_count += 1
            if added_count > 0:
                st.success(f"✓ Saved {added_count} sound effects to the permanent global library! Listed below:")
                st.rerun()

    with col_u2:
        st.write("**Or Add Single Sound Effect with Custom Name:**")
        custom_sfx_single = st.file_uploader("Upload single audio file", type=["mp3", "wav"], key="single_sfx_file")
        custom_sfx_name = st.text_input("Custom SFX Name / Trigger", placeholder="e.g. chainsaw_buzz")
        if custom_sfx_single and custom_sfx_name and st.button("Save to Global Library", use_container_width=True):
            clean_name = re.sub(r'[^\w\s-]', '', custom_sfx_name).strip().lower().replace(' ', '_')
            target_p = SFX_DIR / f"{clean_name}.mp3"
            target_p.write_bytes(custom_sfx_single.read())
            st.success(f"✓ Sound effect '{clean_name}' saved permanently to global library!")
            st.rerun()

    st.markdown(f"#### 🎵 Live Soundboard Registry ({len(all_sfx_dict)} Active Sound Effects)")
    st.caption("Click play to audition any effect. Each of these can be assigned to scenes in Tab 6.")

    sfx_cols = st.columns(3)
    for idx, (name, path) in enumerate(all_sfx_dict.items()):
        is_default = name in sfx_meta
        if is_default:
            icon, label, desc = sfx_meta[name]
            tag_html = '<span class="badge-approved" style="font-size:0.7em;">Built-in</span>'
        else:
            icon, label, desc = ("⭐", name.replace("_", " ").title(), "User Uploaded Global SFX")
            tag_html = '<span class="badge-active" style="font-size:0.7em; background:#3b2a54; color:#d8b4fe; border-color:#8b5cf6;">Global Custom SFX</span>'
        
        with sfx_cols[idx % 3]:
            st.markdown(f"""
            <div style="background:#131722; border:1px solid #2b3345; border-radius:8px; padding:12px; margin-bottom:12px;">
                <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
                    <strong style="color:#ffffff;">{icon} {label}</strong>
                    {tag_html}
                </div>
                <div style="font-size:0.78em; color:#a0aec0; margin-bottom:6px;">Trigger: <code>{name}</code></div>
                <div style="font-size:0.75em; color:#718096; margin-bottom:8px;">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
            if path.exists() and path.stat().st_size > 500:
                st.audio(str(path))
            else:
                st.warning("Audio unavailable")

    st.divider()

    # ---------------- SECTION 3: BACKGROUND MUSIC (BGM) ----------------
    st.markdown("### 🎵 Creepy Horror Background Music (Ambient Drone)")
    col_bgm1, col_bgm2 = st.columns([1, 1])
    with col_bgm1:
        st.write("🎵 **Active Horror Ambience (Auto-ducked to -18dB):**")
        if bgm_track.exists():
            st.audio(str(bgm_track))
    with col_bgm2:
        st.write("📁 **Upload Custom Horror BGM (.mp3 / .wav):**")
        uploaded_bgm = st.file_uploader("Replace ambient drone for all projects", type=["mp3", "wav"], key="bgm_upload")
        if uploaded_bgm:
            target_bgm = MUSIC_DIR / uploaded_bgm.name
            target_bgm.write_bytes(uploaded_bgm.read())
            st.success(f"Custom BGM '{uploaded_bgm.name}' saved! It will be used in final mix.")
            st.rerun()

# ----------------- TAB 5: YOUTUBE AUTO-PUBLISH STUDIO -----------------
with tab_youtube:
    st.subheader("📺 YouTube Auto-Publish & SEO Studio")
    st.caption("Directly publish your rendered horror video to YouTube with automatic timestamps, chapters, and high-CTR SEO tags.")

    final_mp4 = pm.output_dir / f"{pm.slug}_final.mp4"
    meta = pm.load_script()
    scenes = pm.load_scenes()
    durations = {s["scene_number"]: get_media_duration(pm.get_scene_audio_path(s["scene_number"])) for s in scenes}

    # Generate complete SEO package in English / Hinglish (High-CTR)
    raw_title = meta.get("title", f"The Horror of {pm.slug}")
    yt_title = generate_youtube_seo_title(raw_title)
    yt_desc = generate_youtube_seo_description(
        title=yt_title,
        story_summary=meta.get("description", ""),
        scenes=scenes,
        scene_durations=durations,
        tags=meta.get("tags", [])
    )
    yt_tags = meta.get("tags", ["horror story", "hindi horror", "bhootiya kahani", "creepy stories", "scary", "paranormal"])

    col_yt1, col_yt2 = st.columns([1.2, 1.8])

    with col_yt1:
        st.markdown("### 🎬 YouTube Card Preview")
        # Visual mockup of YouTube video card
        thumb_path = pm.get_scene_image_path(1)
        if thumb_path and thumb_path.exists():
            st.image(str(thumb_path), use_container_width=True)
        elif final_mp4.exists():
            st.video(str(final_mp4))
        
        st.markdown(f"""
        <div class="yt-card">
            <h4 style="margin-top:0; color:#ffffff !important;">{yt_title}</h4>
            <p style="color:#aaaaaa; font-size:0.9em; margin-bottom:4px;">Ghost Stories Hindi • 0 views • Just now</p>
            <p style="color:#66fcf1; font-size:0.85em;">4K / 1080p Full HD • Hindi Horror Audio • Subtitles</p>
        </div>
        """, unsafe_allow_html=True)

        if final_mp4.exists():
            st.success("✓ Final 1080p MP4 Ready for Upload!")
        else:
            st.warning("Render video in Tab 1 first.")

    with col_yt2:
        st.markdown("### 🏷️ YouTube SEO Metadata Package")
        
        edit_yt_title = st.text_input("YouTube Video Title", value=yt_title)
        edit_yt_desc = st.text_area("YouTube Description (With Timestamps & Hashtags)", value=yt_desc, height=220)
        edit_yt_tags = st.text_input("YouTube SEO Tags (Comma-separated)", value=", ".join(yt_tags))
        
        privacy_choice = st.selectbox(
            "Video Privacy Status",
            ["private (Recommended for Review)", "unlisted", "public"],
            index=0
        )

        # Scheduler controls
        schedule_enabled = st.checkbox("🕒 Schedule for Later Release (YouTube Scheduled Publishing)", value=False)
        publish_at_iso = None
        if schedule_enabled:
            c_d1, c_d2 = st.columns(2)
            with c_d1:
                sched_date = st.date_input("Release Date", value=datetime.date.today() + datetime.timedelta(days=1), min_value=datetime.date.today())
            with c_d2:
                sched_time = st.time_input("Release Time (Local)", value=datetime.time(19, 0)) # 7:00 PM peak horror audience
            
            # Combine and convert to UTC ISO-8601
            local_dt = datetime.datetime.combine(sched_date, sched_time)
            utc_dt = local_dt.astimezone(datetime.timezone.utc)
            publish_at_iso = utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            st.info(f"📅 Video will remain Private until scheduled release at: **{publish_at_iso}**")

        st.divider()
        st.markdown("### 🚀 Publish Video to YouTube")
        
        c_pub1, c_pub2 = st.columns([1.2, 1.0])
        
        with c_pub1:
            uploader = YouTubeUploader()
            has_oauth = uploader.is_configured()
            
            with st.container():
                st.markdown('<div class="yt-btn">', unsafe_allow_html=True)
                btn_label = "🕒 Schedule Video on YouTube" if schedule_enabled else "🚀 Auto-Upload Video to My YouTube Channel"
                if st.button(btn_label, use_container_width=True):
                    if not final_mp4.exists():
                        st.error("No rendered video found! Please render in Tab 1 first.")
                    else:
                        yt_prog = st.progress(0)
                        yt_status = st.empty()
                        yt_status.info("Connecting to YouTube API and uploading video...")
                        
                        def prog_cb(pct):
                            yt_prog.progress(pct)
                            yt_status.info(f"Uploading to YouTube: {pct}% complete...")

                        priv = "private" if schedule_enabled else privacy_choice.split()[0]
                        tag_list = [t.strip() for t in edit_yt_tags.split(",") if t.strip()]

                        ok, msg, yt_url = uploader.upload_video(
                            video_path=final_mp4,
                            title=edit_yt_title,
                            description=edit_yt_desc,
                            tags=tag_list,
                            privacy_status=priv,
                            publish_at=publish_at_iso if schedule_enabled else None,
                            progress_callback=prog_cb
                        )
                        if ok:
                            st.balloons()
                            st.success(f"🎉 Upload Complete! Video Link: {yt_url}")
                            if schedule_enabled:
                                st.info(f"⏰ Scheduled for premiere at: {publish_at_iso}")
                            st.markdown(f"**Live YouTube Link:** [{yt_url}]({yt_url})")
                        else:
                            st.error(f"Upload Failed: {msg}")
                st.markdown('</div>', unsafe_allow_html=True)

        with c_pub2:
            st.write("🌐 **Manual 1-Click Upload (Instant):**")
            if st.button("Open YouTube Studio Upload", use_container_width=True):
                subprocess.Popen('start https://studio.youtube.com/channel/upload', shell=True)
            st.caption("Opens YouTube Studio where you can drop the MP4 and paste metadata in 5 seconds.")

        # Guidance on OAuth Setup & Direct In-App Uploader
        with st.expander("🔑 Connect YouTube Channel (Upload client_secrets.json)", expanded=not has_oauth):
            if has_oauth:
                st.success("🟢 YouTube API Status: OAuth Credentials Configured & Ready!")
            else:
                st.info("⚪ YouTube API Status: Not connected yet. Upload your client_secrets.json file below:")

            yt_json_up = st.file_uploader("Upload client_secrets.json from Google Cloud", type=["json"], key="direct_yt_json_up")
            if yt_json_up:
                from horror_automation.modules.youtube_uploader import CLIENT_SECRETS_FILE
                CLIENT_SECRETS_FILE.write_bytes(yt_json_up.read())
                st.success("✓ client_secrets.json saved! YouTube Auto-Upload is now active.")
                st.rerun()

            st.markdown("""
            **Automated Upload Kaise Enable Karein (100% Free - 0 Cost):**
            1. [Google Cloud Console](https://console.cloud.google.com/) par jaiye aur ek Free Project banaiye.
            2. **APIs & Services** > **Library** me jakar **YouTube Data API v3** search karke **Enable** kijiye.
            3. **Credentials** > **Create Credentials** > **OAuth Client ID** chuniye (Application type: *Desktop App*).
            4. Download karke upar **Upload client_secrets.json** me drop kar dein!
            5. Uske baad bas **'Auto-Upload Video to My YouTube Channel'** click kijiye — video seedha aapke channel par upload ho jayega!
            """)

# ----------------- TAB 6: SCENE BREAKDOWN & PROMPTS -----------------
with tab_scenes:
    st.subheader(f"Detailed Scene Breakdown & Script Editor ({len(existing_scenes)} Scenes)")
    if not existing_scenes:
        st.info("No scenes available. Generate a story in Tab 1 first.")
    else:
        st.caption("Each scene has its Hindi narration, English visual prompt, character consistency markers, and sound effect cue.")
        
        all_avail_sfx = ["none"] + sorted(list(AudioManager.get_all_sfx_library().keys()))
        
        for idx, scene in enumerate(existing_scenes):
            s_num = scene.get("scene_number", idx + 1)
            sfx = str(scene.get("sfx_cue", "none")).strip().lower().replace(" ", "_")
            if sfx not in all_avail_sfx:
                sfx = "none"
            
            with st.expander(f"Scene {s_num:02d} | SFX: [{sfx}] | Camera: {scene.get('camera_angle', 'Cinema')}", expanded=False):
                c1, c2 = st.columns([1, 1])
                with c1:
                    st.write("**Hindi Spoken Narration:**")
                    narr = st.text_area(f"Narration #{s_num}", value=scene.get("narration_text", ""), key=f"t6_narr_{s_num}")
                    scene["narration_text"] = narr
                    
                    # SFX Selector from global library
                    sfx_idx = all_avail_sfx.index(sfx) if sfx in all_avail_sfx else 0
                    chosen_sfx = st.selectbox(
                        f"Assign Horror SFX Trigger #{s_num}", 
                        all_avail_sfx, 
                        index=sfx_idx, 
                        key=f"t6_sfx_select_{s_num}"
                    )
                    scene["sfx_cue"] = chosen_sfx
                    
                    st.write(f"**Character Notes:** {scene.get('character_description', 'N/A')}")
                    
                    # Scene Audio Player & Upload
                    sc_aud = pm.get_scene_audio_path(s_num)
                    if sc_aud.exists() and sc_aud.stat().st_size > 500:
                        st.caption(f"🎧 Scene {s_num} Voiceover ({get_media_duration(sc_aud):.1f}s):")
                        st.audio(str(sc_aud))
                    else:
                        st.caption(f"⚪ No voiceover audio yet for Scene {s_num}")
                    
                    # Direct Scene VO uploader
                    scene_vo_up = st.file_uploader(f"Upload Custom VO for Scene {s_num}", type=["mp3", "wav"], key=f"t6_vo_up_{s_num}")
                    if scene_vo_up:
                        sc_aud.write_bytes(scene_vo_up.read())
                        st.success(f"✓ Scene {s_num} VO uploaded!")
                        st.rerun()

                with c2:
                    st.write("**English Visual Prompt:**")
                    prompt = st.text_area(f"Prompt #{s_num}", value=scene.get("image_prompt", ""), key=f"t6_p_{s_num}")
                    scene["image_prompt"] = prompt
                    
                    adj = st.text_input(f"Adjustment instruction for Scene {s_num}:", key=f"t6_adj_{s_num}")
                    if st.button(f"Regenerate Scene {s_num}", key=f"t6_btn_{s_num}"):
                        scene_obj = Scene(**scene)
                        updated = regenerate_single_scene(scene_obj, "", adj, api_key=custom_gemini_key)
                        existing_scenes[idx] = updated.model_dump()
                        pm.save_scenes(existing_scenes)
                        st.success(f"Scene {s_num} updated!")
                        st.rerun()

        if st.button("Save All Scene Modifications"):
            pm.save_scenes(existing_scenes)
            st.success("Saved all scene modifications.")

# ----------------- TAB 7: RECENT WORKS & PROJECTS -----------------
with tab_recent:
    st.subheader("📁 Recent Works & Project Library")
    st.caption("Browse all your previously generated horror stories, inspect render status, preview videos, and publish directly to YouTube.")
    
    all_proj_names = ProjectManager.list_all_projects()
    if not all_proj_names:
        st.info("No projects found in storage.")
    else:
        for p_name in all_proj_names:
            p_inst = ProjectManager(p_name)
            p_meta = p_inst.load_script()
            p_scenes = p_inst.load_scenes()
            p_video = p_inst.output_dir / f"{p_name}_final.mp4"
            p_thumb = p_inst.get_scene_image_path(1)
            
            p_has_video = p_video.exists()
            p_vid_size_mb = p_video.stat().st_size / (1024 * 1024) if p_has_video else 0
            p_vid_dur = get_media_duration(p_video) if p_has_video else 0
            
            with st.container():
                st.markdown(f"""
                <div class="project-card">
                    <div style="display:flex; justify-content:space-between; align-items:center;">
                        <h3 style="margin:0; color:#66fcf1 !important;">{p_meta.get('title', p_name)}</h3>
                        <span class="{'badge-approved' if p_has_video else 'badge-active'}">
                            {'🟢 1080p Video Ready' if p_has_video else '🟡 Draft / Scenes Ready'}
                        </span>
                    </div>
                    <p style="color:#a0aec0; font-size:0.9em; margin-top:6px; margin-bottom:2px;">
                        Slug: <code>{p_name}</code> &nbsp;|&nbsp; Scenes: <strong>{len(p_scenes)}</strong> &nbsp;|&nbsp; Duration: <strong>{p_vid_dur:.1f}s</strong> &nbsp;|&nbsp; Size: <strong>{p_vid_size_mb:.1f} MB</strong>
                    </p>
                </div>
                """, unsafe_allow_html=True)
                
                c_card1, c_card2, c_card3 = st.columns([1.5, 2.5, 1.2])
                with c_card1:
                    if p_thumb and p_thumb.exists():
                        st.image(str(p_thumb), caption=f"Scene 1 Thumbnail", use_container_width=True)
                    else:
                        st.caption("No thumbnail preview available")
                
                with c_card2:
                    if p_has_video:
                        with st.expander(f"▶️ Play Video: {p_meta.get('title', p_name)}", expanded=False):
                            st.video(str(p_video))
                    else:
                        st.write("Video not rendered yet. Select this project from sidebar to finish production.")
                    st.write(f"**Description:** {p_meta.get('description', 'Hindi Horror Story')[:120]}...")
                
                with c_card3:
                    if p_has_video:
                        with open(p_video, "rb") as pvf:
                            st.download_button(
                                label="⬇️ Download MP4",
                                data=pvf,
                                file_name=f"{p_name}_final.mp4",
                                mime="video/mp4",
                                key=f"dl_rec_{p_name}",
                                use_container_width=True
                            )
                    if st.button("📁 Open Folder", key=f"open_rec_{p_name}", use_container_width=True):
                        subprocess.Popen(f'explorer "{p_inst.project_dir}"')
                st.divider()
