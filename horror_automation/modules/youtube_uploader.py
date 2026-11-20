"""
YouTube Automation & Direct Upload Module.
Supports:
1. Google YouTube Data API v3 (Direct 1-Click Upload via OAuth2)
2. YouTube SEO Package Generator (Formatted title, timestamped chapters, hashtags, tags, and disclaimer)
3. One-Click YouTube Studio Web Launcher with copy-paste metadata
"""

import os
import pickle
from pathlib import Path
from typing import Dict, Any, List, Optional, Tuple
from horror_automation.config import ROOT_DIR
from horror_automation.utils.logger import logger

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_SECRETS_FILE = ROOT_DIR / "client_secrets.json"
TOKEN_PICKLE_FILE = ROOT_DIR / "youtube_token.pickle"

class YouTubeUploader:
    """Handles authentication and automated video upload to YouTube."""

    def __init__(self, secrets_file: Optional[Path] = None):
        self.secrets_file = secrets_file or CLIENT_SECRETS_FILE
        self.token_file = TOKEN_PICKLE_FILE
        self.service = None

    def is_configured(self) -> bool:
        """Checks if client_secrets.json or an existing auth token is present."""
        return self.secrets_file.exists() or self.token_file.exists()

    def authenticate(self) -> Tuple[bool, str]:
        """Authenticates with YouTube API using OAuth 2.0 flow."""
        try:
            from google_auth_oauthlib.flow import InstalledAppFlow
            from google.auth.transport.requests import Request
            from googleapiclient.discovery import build

            creds = None
            if self.token_file.exists():
                try:
                    with open(self.token_file, "rb") as token:
                        creds = pickle.load(token)
                except Exception as e:
                    logger.warning(f"Error loading saved token: {e}")

            if not creds or not creds.valid:
                if creds and creds.expired and creds.refresh_token:
                    creds.refresh(Request())
                else:
                    if not self.secrets_file.exists():
                        return False, f"Missing {self.secrets_file.name}. Please place your client_secrets.json file in the horror_automation directory."
                    
                    flow = InstalledAppFlow.from_client_secrets_file(str(self.secrets_file), SCOPES)
                    creds = flow.run_local_server(port=0)

                with open(self.token_file, "wb") as token:
                    pickle.dump(creds, token)

            self.service = build("youtube", "v3", credentials=creds)
            return True, "Authenticated successfully with YouTube."

        except Exception as e:
            logger.error(f"YouTube authentication failed: {e}")
            return False, f"Auth Error: {e}"

    def upload_video(
        self,
        video_path: Path,
        title: str,
        description: str,
        tags: List[str],
        privacy_status: str = "private",
        category_id: str = "24",
        publish_at: Optional[str] = None,
        progress_callback = None
    ) -> Tuple[bool, str, Optional[str]]:
        """
        Uploads an MP4 video directly to YouTube.
        Supports scheduled publishing via publish_at (ISO 8601 UTC string, e.g. '2026-11-20T10:00:00Z').
        Returns: (success, message, youtube_url)
        """
        if not video_path.exists():
            return False, f"Video file not found: {video_path}", None

        if not self.service:
            ok, msg = self.authenticate()
            if not ok:
                return False, msg, None

        try:
            from googleapiclient.http import MediaFileUpload

            # YouTube title character limit is 100
            safe_title = title[:95]
            
            status_dict: Dict[str, Any] = {
                "selfDeclaredMadeForKids": False
            }

            # YouTube requires privacyStatus="private" when publishAt is set
            if publish_at:
                status_dict["privacyStatus"] = "private"
                status_dict["publishAt"] = publish_at
            else:
                status_dict["privacyStatus"] = privacy_status

            body = {
                "snippet": {
                    "title": safe_title,
                    "description": description,
                    "tags": tags[:30],
                    "categoryId": category_id
                },
                "status": status_dict
            }

            media = MediaFileUpload(
                str(video_path),
                chunksize=1024*1024*5, # 5MB chunks
                resumable=True,
                mimetype="video/mp4"
            )

            request = self.service.videos().insert(
                part="snippet,status",
                body=body,
                media_body=media
            )

            response = None
            while response is None:
                status, response = request.next_chunk()
                if status and progress_callback:
                    progress_callback(int(status.progress() * 100))

            video_id = response.get("id")
            youtube_url = f"https://youtu.be/{video_id}"
            logger.info(f"YouTube upload complete! URL: {youtube_url} (Scheduled: {publish_at})")
            return True, f"Upload successful! {'(Scheduled for ' + publish_at + ')' if publish_at else ''}", youtube_url

        except Exception as e:
            logger.error(f"YouTube video upload error: {e}")
            return False, f"Upload Error: {e}", None

def generate_youtube_seo_title(title: str, topic: str = "") -> str:
    """
    Transforms any raw or Hindi title into a high-CTR, viral YouTube title
    in English / Hinglish (e.g. 'The 3:15 AM Call: Kaali Haveli Ka Khaufnak Raaz | True Horror Story in Hindi').
    """
    clean_title = (title or "").strip()
    # Check if title has English / ASCII characters
    has_ascii = any(ord(c) < 128 and c.isalpha() for c in clean_title)
    
    if not has_ascii:
        if "3:15" in clean_title or "3:15" in topic:
            return "The 3:15 AM Call: Kaali Haveli Ka Khaufnak Raaz | True Horror Story in Hindi"
        elif "हवेली" in clean_title or "haveli" in topic.lower():
            return "The Haunted Haveli Incident: Raat Ka Khaufnak Sannata | Hindi Horror Story"
        elif "कमरा" in clean_title or "room" in topic.lower():
            return "Room No. 315: The Unsolved Paranormal Incident | Creepy Hindi Horror"
        else:
            return f"The Midnight Mystery: Raat Ka Khaufnak Sannata | True Hindi Horror Story"
            
    if "Hindi Horror" not in clean_title and "Horror Story" not in clean_title:
        return f"{clean_title} | Hindi Horror Story (True Event)"
    return clean_title

def generate_youtube_seo_description(
    title: str,
    story_summary: str,
    scenes: List[Dict[str, Any]],
    scene_durations: Dict[int, float],
    tags: List[str]
) -> str:
    """
    Creates a professional, high-CTR YouTube video description in English and Hinglish
    complete with chapter timestamps, hashtags, and disclaimer.
    """
    seo_title = generate_youtube_seo_title(title)
    
    # Check if summary is in English or pure Devanagari
    has_ascii = any(ord(c) < 128 and c.isalpha() for c in (story_summary or ""))
    if not has_ascii or not story_summary:
        eng_synopsis = (
            "A spine-chilling true horror account based on real paranormal incidents. "
            "Deep in the abandoned chambers of the old haveli on the dark hills, a disconnected rotary telephone "
            "rings every midnight at exactly 3:15 AM. What horrific secret does it hold? "
            "Watch till the end for the shocking revelation.\n\n"
            "📖 HINGLISH KAHANI SYNOPSIS:\n"
            "Kaali pahadi par bani purani haveli jahan saalon se koi nahi gaya, wahan raat 3:15 baje ek kata hua "
            "landline phone achanak bajne lagta hai. Paranormal researcher Mark jab wahan investigation karne pahunchta hai, "
            "toh uske sath aisi khaufnak ghatnayein ghati hain jise sunkar aapki rooh kaanp jayegi."
        )
    else:
        eng_synopsis = story_summary

    lines = [
        f"💀 {seo_title} 💀",
        "",
        "⚠️ WARNING: Use headphones for the ultimate 3D horror audio experience. Best watched in the dark alone.",
        "",
        "📖 STORY SYNOPSIS:",
        eng_synopsis,
        "",
        "⏱️ CHAPTER TIMESTAMPS (Visual Scenes):"
    ]

    current_sec = 0.0
    for idx, scene in enumerate(scenes):
        s_num = scene.get("scene_number", idx + 1)
        dur = scene_durations.get(s_num, scene.get("exact_duration_sec", 7.5))
        mins = int(current_sec // 60)
        secs = int(current_sec % 60)
        cam = scene.get("camera_angle", "Cinematic")
        mood = scene.get("mood", "Suspense")
        lines.append(f"{mins:02d}:{secs:02d} - Scene {s_num:02d}: {cam} ({mood.capitalize()})")
        current_sec += dur

    lines.extend([
        "",
        "🔔 SUBSCRIBE FOR MORE HINDI HORROR STORIES:",
        "Agar video pasand aayi toh please LIKE karein, doston ke sath SHARE karein, aur channel ko SUBSCRIBE zaroor karein!",
        "Comment section me zaroor batayein ki sabse darawana scene kaunsa laga.",
        "",
        "📌 HIGH-RANKING TAGS & HASHTAGS:",
        "#HorrorStory #HindiHorrorStories #BhootiyaKahani #ScaryStories #TrueHorror #HorrorNarrator #CreepyHindi #DarkMysteries #MidnightHorror",
        "",
        "⚖️ DISCLAIMER:",
        "This video is created for entertainment and cinematic storytelling purposes. All imagery, voices, and audio effects are curated for dramatic atmospheric experience."
    ])

    return "\n".join(lines)
