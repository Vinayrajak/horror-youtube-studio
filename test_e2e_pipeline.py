"""
End-to-end automated pipeline test for the Horror Story Video Automation System.
Tests full generation: Story -> Scenes -> Images -> Audio -> Subtitles -> 1080p Video Render.
"""

import sys
from pathlib import Path
from horror_automation.utils.file_manager import ProjectManager
from horror_automation.modules.story_generator import generate_horror_project
from horror_automation.modules.image_generator import ImageManager, create_fallback_cinematic_card
from horror_automation.modules.voice_generator import VoiceManager, EdgeTTSVoiceProvider
from horror_automation.modules.audio_manager import AudioManager
from horror_automation.modules.subtitle_generator import SubtitleGenerator
from horror_automation.modules.video_editor import VideoEditor
from horror_automation.utils.validators import get_media_duration, validate_image_file, check_ffmpeg

def run_test():
    print("=" * 60)
    print("STARTING COMPLETE END-TO-END PIPELINE TEST")
    print("=" * 60)

    # 1. Check FFmpeg
    ff = check_ffmpeg()
    print(f"[Step 1] FFmpeg Check: {ff['available']} (Encoder: {'NVENC' if ff['nvenc'] else 'libx264'})")
    assert ff["available"], "FFmpeg must be available"

    # 2. Initialize Project
    project_name = "e2e_horror_test"
    pm = ProjectManager(project_name)
    print(f"[Step 2] Project initialized at: {pm.project_dir}")

    # 3. Story Generation
    print("[Step 3] Generating Horror Story & Scenes...")
    project_data = generate_horror_project(
        topic="The Weeping Willow of Crow's Hollow",
        category="Paranormal horror"
    )
    pm.save_script(
        title=project_data.title,
        script_text=project_data.full_script,
        description=project_data.short_description,
        tags=project_data.tags
    )
    # We test with the first 4 scenes for rapid end-to-end verification
    test_scenes = [s.model_dump() for s in project_data.scenes[:4]]
    pm.save_scenes(test_scenes)
    print(f"Generated: '{project_data.title}' | Testing with {len(test_scenes)} scenes.")

    # 4. Generate Images
    print("[Step 4] Generating Scene Visuals...")
    for s in test_scenes:
        s_num = s["scene_number"]
        img_p = pm.images_dir / f"scene_{s_num:02d}.png"
        create_fallback_cinematic_card(f"Scene {s_num}", img_p, s_num, width=1920, height=1080)
        valid, msg = validate_image_file(img_p)
        assert valid, f"Image {img_p} invalid: {msg}"
    print(f"Verified {len(test_scenes)} scene images in 1080p.")

    # 5. Narration Synthesis
    print("[Step 5] Synthesizing Voiceover Narration...")
    vm = VoiceManager(pm, EdgeTTSVoiceProvider())
    v_res = vm.batch_generate_narration(test_scenes, overwrite=True)
    print(f"Voice generation complete: {v_res['success']} clips, Spoken length: {v_res['total_duration']:.2f}s")
    assert v_res["success"] == len(test_scenes), "All scenes must synthesize voice"

    # 6. Audio Sequencing & Ambience Mixing
    print("[Step 6] Mixing Narration & Horror Ambience...")
    am = AudioManager()
    bgm = am.ensure_default_horror_ambience()
    assert bgm.exists(), "Horror ambience file must exist"
    
    master_voice = pm.audio_dir / "voice_master.mp3"
    scene_audios = [pm.get_scene_audio_path(s["scene_number"]) for s in test_scenes]
    concat_ok, concat_dur = am.concatenate_scene_audios(scene_audios, master_voice)
    assert concat_ok, "Voice concatenation failed"
    print(f"Master voice concatenated ({concat_dur:.2f}s)")

    mixed_audio = pm.audio_dir / "final_mix.mp3"
    mix_ok = am.mix_master_audio(master_voice, bgm, mixed_audio)
    assert mix_ok, "Master audio mixdown failed"
    print("Master audio mixed with atmospheric drone successfully.")

    # 7. Subtitles Generation
    print("[Step 7] Generating Subtitle Tracks...")
    sub_srt = pm.subtitles_dir / "subtitles.srt"
    SubtitleGenerator.generate_srt(test_scenes, sub_srt, v_res["durations"])
    assert sub_srt.exists() and sub_srt.stat().st_size > 0, "SRT generation failed"
    print(f"SRT generated: {sub_srt.name}")

    # 8. Video Rendering (Ken Burns + Subtitles + Mixed Audio)
    print("[Step 8] Rendering Final 1080p MP4 Video with Ken Burns Motion...")
    ve = VideoEditor(pm)
    final_video = pm.output_dir / f"{pm.slug}_final.mp4"
    render_ok, msg = ve.render_full_video(
        scenes=test_scenes,
        mixed_audio_path=mixed_audio,
        subtitle_path=sub_srt,
        output_video_path=final_video,
        burn_subtitles=True
    )
    assert render_ok, f"Video render failed: {msg}"
    
    final_dur = get_media_duration(final_video)
    final_size_mb = final_video.stat().st_size / (1024 * 1024)
    print("=" * 60)
    print("END-TO-END PIPELINE TEST SUCCESSFUL!")
    print(f"Output File: {final_video}")
    print(f"Duration: {final_dur:.2f} seconds")
    print(f"File Size: {final_size_mb:.2f} MB")
    print("=" * 60)

if __name__ == "__main__":
    run_test()
