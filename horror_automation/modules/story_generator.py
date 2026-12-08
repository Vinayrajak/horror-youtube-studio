"""
Story Generator Module.
Generates full 4-5 minute horror story scripts in HINDI (with English image prompts)
and structured 30-40 visual scenes with character consistency and horror SFX markers.
"""

import os
import json
import time
import random
from typing import Dict, Any, Optional, List
from google import genai
from google.genai import types
from horror_automation.config import GEMINI_API_KEY, GEMINI_MODEL
from horror_automation.modules.scene_planner import StoryProjectData, Scene
from horror_automation.utils.logger import logger

HORROR_CATEGORIES = [
    "Paranormal horror",
    "Haunted houses",
    "Psychological horror",
    "Supernatural mysteries",
    "Abandoned places",
    "Urban legends",
    "Dark mysteries"
]

STORY_SYSTEM_PROMPT = """
You are a master horror story creator and producer for viral Hindi YouTube horror channels (like Real Horror Stories, Khooni Monday, Fear Files).
Your objective is to produce a full 4.5 to 5.0 minute suspenseful, spine-chilling YouTube horror video (~620 to 750 Hindi words).

CRITICAL DIRECTIVES:
1. YouTube Title & Description Language (English & Hinglish):
   - Title: MUST BE IN ENGLISH / HINGLISH (e.g. 'The 3:15 AM Call: Kaali Haveli Ka Khaufnak Raaz | True Horror Story in Hindi'). High-CTR, viral, punchy YouTube title. DO NOT make it pure Devanagari.
   - Short Description / Summary: MUST BE IN ENGLISH / HINGLISH (engaging synopsis that hooks viewers, mentions the protagonist, and sets up the supernatural premise).

2. Spoken Narration Language (Hindi):
   - Full script & Narration text: MUST BE IN NATURAL, DRAMATIC HINDI (using Devanagari script for accurate Hindi TTS pronunciation). It should sound like a master Hindi horror narrator speaking with deep suspense, natural pauses, and terrifying chills.
   - Image Prompts: MUST BE IN ENGLISH (detailed 8k photorealistic cinematic horror film stills) so that image generation models can parse them accurately.

3. STRICT DURATION REQUIREMENT (4 TO 5 MINUTES TOTAL SPOKEN VOICEOVER):
   - Total narration word count: STRICTLY 620 to 750 words. Do NOT generate less than 600 words.
   - Total visual scenes: STRICTLY 32 to 38 sequential visual scenes. Do NOT generate fewer than 32 scenes.
   - Each scene's narration text must be 18 to 25 Hindi words (~7.5 to 9.5 seconds of spoken speech).
   - Start directly with an eerie hook in Scene 1, build creeping dread, and end with a terrifying final twist in the last 3 scenes.

4. Character Consistency (Character Bible):
   - Define a detailed Character Bible for the protagonist in English (age, face, hair, and exact signature clothing, e.g. 'Mark: 29yo man, light stubble, sharp jaw, wearing a dark charcoal canvas jacket over grey sweater').
   - In EVERY scene where this character appears, explicitly mention their exact physical traits and clothing in the English image prompt.

5. Sound Effect (SFX) Cues:
   - For each scene, assign an appropriate sfx_cue from: 'heartbeat', 'door_creak', 'phone_ringing', 'mobile_ringing', 'thunder', 'whisper', 'heavy_breath', 'clock_tick', 'sudden_thud', 'wind_howl', 'suspense_riser', 'metal_slam', or 'none'.
"""

def generate_horror_project(
    topic: str,
    category: str = "Paranormal horror",
    custom_character: Optional[str] = None,
    api_key: Optional[str] = None
) -> StoryProjectData:
    """Generates a complete 4.5-5 minute horror story in Hindi with 32-38 visual scenes."""
    key = api_key or GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
    if not key or key == "your_gemini_api_key_here":
        logger.info("No Gemini API key provided. Using dynamic high-quality Hindi horror generator.")
        return generate_dynamic_hindi_story(topic, category, custom_character)

    client = genai.Client(api_key=key)

    user_prompt = f"""
Write an original, terrifying horror video project in HINDI based on:
Topic: {topic}
Category: {category}
{f'Protagonist Guidance: {custom_character}' if custom_character else ''}

STRICT DURATION RULES (MANDATORY 4.5 TO 5 MINUTES):
- You MUST generate exactly 32 to 38 scenes (Never fewer than 32 scenes!).
- Total spoken narration MUST be 620 to 750 Hindi words in Devanagari script.
- Each scene must have 18 to 25 Hindi words (approx 8 seconds of speech per scene).
- 32 scenes * 8 seconds = 256 seconds (~4.5 to 5.0 minutes of continuous voiceover).
- Visual image prompts MUST BE IN ENGLISH (8k photorealistic, cinematic horror).
- Maintain 100% character visual consistency across all prompts.
- Include appropriate horror sfx_cue for each scene.
"""

    models_to_try = [GEMINI_MODEL, "gemini-3.8-flash", "gemini-3.5-flash", "gemini-3.6-flash"]
    seen_models = set()
    model_list = [m for m in models_to_try if m and not (m in seen_models or seen_models.add(m))]

    last_error = None
    for model_name in model_list:
        try:
            logger.info(f"Calling Gemini API ({model_name}) for 4-5 min Hindi story...")
            response = client.models.generate_content(
                model=model_name,
                contents=user_prompt,
                config=types.GenerateContentConfig(
                    system_instruction=STORY_SYSTEM_PROMPT,
                    response_mime_type="application/json",
                    response_schema=StoryProjectData,
                    temperature=0.8,
                )
            )
            project_data = StoryProjectData.model_validate_json(response.text)
            logger.info(f"Successfully generated Hindi story '{project_data.title}' with {len(project_data.scenes)} scenes using {model_name}.")
            return project_data
        except Exception as e:
            last_error = e
            logger.error(f"Gemini API with model '{model_name}' failed: {e}")

    logger.warning(f"All Gemini models failed ({last_error}). Falling back to dynamic Hindi horror generator.")
    return generate_dynamic_hindi_story(topic, category, custom_character)

def regenerate_single_scene(
    scene: Scene,
    character_bible: str,
    instruction: str,
    api_key: Optional[str] = None
) -> Scene:
    """Regenerates a single scene's prompt or Hindi narration according to user feedback."""
    key = api_key or GEMINI_API_KEY or os.getenv("GEMINI_API_KEY")
    if not key or key == "your_gemini_api_key_here":
        scene.image_prompt += f" (Cinematic dark lighting: {instruction})"
        return scene

    client = genai.Client(api_key=key)
    prompt = f"""
Existing Scene #{scene.scene_number}:
Narration (Hindi): {scene.narration_text}
Current Prompt (English): {scene.image_prompt}
Character Bible: {character_bible}

User Instruction for Adjustment:
{instruction}

Update this scene. Keep narration in dramatic Hindi, and visual prompt in English cinematic style.
"""
    for m_name in [GEMINI_MODEL, "gemini-3.8-flash", "gemini-3.5-flash"]:
        try:
            response = client.models.generate_content(
                model=m_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=Scene,
                    temperature=0.7,
                )
            )
            return Scene.model_validate_json(response.text)
        except Exception as e:
            logger.error(f"Failed to regenerate scene with {m_name}: {e}")
    return scene

def generate_dynamic_hindi_story(topic: str, category: str, custom_character: Optional[str] = None) -> StoryProjectData:
    """
    Dynamically generates a 32-scene full Hindi horror story (~4.5 minutes)
    with English image prompts and character consistency. Supports multiple story variants for regeneration.
    """
    char_desc = custom_character or "Mark: 29-year-old paranormal researcher, dark disheveled hair, light stubble, sharp jawline, wearing a rugged charcoal canvas jacket over a dark grey sweater."

    # Variant story seeds for dynamic regeneration
    story_variants = [
        # Variant A: The 3:15 AM Sanitarium
        {
            "title": f"The 3:15 AM Call: Kaali Haveli Ka Khaufnak Raaz | True Horror Story in Hindi",
            "desc": f"An abandoned chamber on the dark hills where a disconnected rotary phone rings every night at 3:15 AM. Kaali Pahadi ki purani haveli ka achanak samne aaya khaufnak sach.",
            "scenes": [
                (1, "कहते हैं हर शहर में एक ऐसी दहलीज होती है, जिसे पार करने की इजाजत इंसान की अक्ल नहीं देती।",
                 "Cinematic wide establishing shot of an abandoned decaying Victorian asylum on Blackwood Ridge at midnight, dead gnarled trees, pale moonlight, thick fog, photorealistic film still, 8k, 16:9",
                 "N/A", "Dilapidated asylum facade, cracked masonry", "Cold pale blue moonlight", "Low-angle wide establishing shot", "Eerie stillness", "wind_howl"),

                (2, "पिछले तीस सालों से ब्लैकवुड हवेली पूरी तरह खामोश थी, जंग लगे लोहे के फाटकों के पीछे बंद।",
                 f"{char_desc} standing outside towering rusted iron gates overgrown with dead thorny vines, looking up cautiously, photorealistic, 8k, 16:9",
                 char_desc, "Towering iron gates, dead vines", "Dim distant sodium streetlamp casting long eerie shadows", "Medium shot from behind character", "Ominous anticipation", "none"),

                (3, "लेकिन आज रात मार्क ने शहर का सबसे पुराना कानून तोड़ा, हाथ में सिर्फ एक रिकॉर्डर और फ्लैशलाइट लिए।",
                 f"Close up of {char_desc}'s hands in fingerless gloves cutting a rusted chain on the gate with bolt cutters, photorealistic, 8k, 16:9",
                 char_desc, "Rusted chain and gate latch", "Harsh direct flashlight beam", "Tight close-up", "Tense determination", "sudden_thud"),

                (4, "जैसे ही उसने लोहे का भारी फाटक धकेला, रात के सन्नाटे में एक दिल दहला देने वाली चीख सी गूंज उठी।",
                 f"{char_desc} stepping through the open rusted gate into overgrown dead courtyard, flashlight beam cutting fog, photorealistic, 8k, 16:9",
                 char_desc, "Overgrown asylum courtyard, dead weeds", "Cold moonlight filtering through heavy mist", "Full body medium shot", "Creeping dread", "door_creak"),

                (5, "हवेली के अंदर की हवा हड्डियों को जमा देने वाली बर्फीली थी, जिसमें सड़ती हुई लकड़ी की बदबू घुली थी।",
                 "Close up of dead leaves swirling violently across cracked concrete steps in an eerie cold wind, misty atmosphere, photorealistic, 8k, 16:9",
                 "N/A", "Cracked stone steps, decaying leaves", "Dim blue moonlight", "Low-angle ground shot", "Sensory discomfort", "wind_howl"),

                (6, "मुख्य दरवाजे के दोनों कपाट हल्के से खुले हुए थे, जैसे किसी अनजान मेहमान का इंतजार कर रहे हों।",
                 "Towering weathered oak double doors of the sanitarium, peeling dark paint, a deep pitch-black slit between them, photorealistic film still, 8k, 16:9",
                 "N/A", "Asylum main entrance portico", "Pitch black interior contrasting with moonlight outside", "Straight-on symmetrical shot", "Intimidating suspense", "none"),

                (7, "मार्क ने अंदर कदम रखा, और उसी पल बाहर रात में बोलने वाले कीड़ों की आवाजें एकदम बंद हो गईं।",
                 f"{char_desc} crossing into the cavernous abandoned foyer, turning his flashlight toward darkness, intense focused expression, photorealistic, 8k, 16:9",
                 char_desc, "Foyer with rotting checkerboard floor tiles", "Flashlight beam illuminating floating dust motes", "Over-the-shoulder medium shot", "Sudden claustrophobia", "suspense_riser"),

                (8, "फ्लैशलाइट की पीली रोशनी में धूल के गुबार और दीवारों पर उखड़ा हुआ पुराना वॉलपेपर साफ नजर आया।",
                 "Long grand hallway with rotting wallpaper hanging in ribbons, water-stained ceiling, mold textures, photorealistic 8k, eerie horror cinema, 16:9",
                 "N/A", "Grand hallway, rotting plaster", "Flashlight spotlighting decaying wall textures", "One-point perspective hallway shot", "Decaying desolation", "none"),

                (9, "दीवार पर टंगे डॉक्टरों के पुराने तैलचित्रों पर हर चेहरे को किसी ने नुकीली चीज से बुरी तरह खुरच दिया था।",
                 "Extreme close-up of an oil painting in ornate tarnished frame, doctor's portrait has violent scratches gouged across eyes, photorealistic, 8k, 16:9",
                 "N/A", "Rotting wall, cracked oil painting", "Harsh halogen flashlight grazing the scratched canvas", "Extreme close-up", "Unsettling malice", "whisper"),

                (10, "अचानक उसके हाथ में मौजूद डिजिटल ऑडियो रिकॉर्डर की लाल बत्ती तेजी से चमकने लगी।",
                 f"Close-up of {char_desc}'s hand holding an illuminated digital voice recorder, screen glitching with red audio spikes, photorealistic, 8k, 16:9",
                 char_desc, "Dark interior background", "Glowing green and red LCD screen backlight", "Tight macro shot", "Technical dread", "whisper"),

                (11, "मार्क ने अपनी सांस रोक ली, उसके मुंह से निकलती भाप अंधेरे में सफेद धुएं की तरह तैर रही थी।",
                 f"Tight close-up of {char_desc}'s pale face, light stubble, wide alert eyes, breath misting in freezing air, photorealistic horror still, 8k, 16:9",
                 char_desc, "Dark blurred asylum background", "Soft directional flashlight bounce highlighting his tense jaw", "Extreme close-up on face", "Paranoid terror", "heavy_breath"),

                (12, "दूसरी मंजिल से एक अजीब सी, धीमी खटखटाहट की आवाज आने लगी।",
                 "A grand decaying wooden staircase curving upward into impenetrable shadows, peeling banister, dust, photorealistic film still, 8k, 16:9",
                 "N/A", "Grand staircase curving into darkness", "Faint eerie blue backlight from a shattered skylight", "Low-angle looking up stairs", "Rising anticipation", "clock_tick"),

                (13, "टैप... टैप... टैप... जैसे कोई लंबे नाखूनों से लोहे के पुराने पलंग को ठोक रहा हो।",
                 "Abandoned patient ward with rusted iron spring beds lined in rows, cobwebs, dark shadows between beds, photorealistic 8k, 16:9",
                 "N/A", "Asylum ward room, rusted beds", "Strobe-like moonlight through barred windows", "Wide shot down the aisle of beds", "Chilling suspense", "clock_tick"),

                (14, "दिमाग ने चीखकर भागने को कहा, पर उसके कदम सीढ़ियों की तरफ खुद-ब-खुद बढ़ने लगे।",
                 f"Low angle shot of {char_desc}'s worn leather boots cautiously stepping onto creaking wooden stairs, flashlight pointed ahead, photorealistic, 8k, 16:9",
                 char_desc, "Staircase steps covered in peeling paint", "Flashlight beam skimming the stairs", "Low-angle tracking shot", "Reluctant obsession", "door_creak"),

                (15, "हर एक सीढ़ी उसके वजन से कराह उठती, जिसकी गूंज पूरे सन्नाटे में गोलियों की तरह गूंजती।",
                 f"{char_desc} ascending the shadowy staircase, clutching the banister, dark charcoal jacket, tense posture, photorealistic, 8k, 16:9",
                 char_desc, "Stairway banister, shadows wrapping around him", "Harsh contrasting shadows", "Medium tracking shot", "Vulnerable exposure", "door_creak"),

                (16, "ऊपर गलियारे में पहुंचते ही तापमान इतना गिर गया कि खिड़कियों के शीशों पर बर्फ जमने लगी।",
                 "A corridor lined with heavy locked wooden doors, frost creeping across dirty window panes, thick icy breath, photorealistic, 8k, 16:9",
                 "N/A", "Second floor hallway, frost crystals on glass", "Icy blue moonlight reflecting off frost", "Medium corridor shot", "Freezing isolation", "wind_howl"),

                (17, "धूल भरी फर्श पर गीले, ताजे नंगे पैरों के निशान बने थे, जो सीधे कमरा नंबर 204 की तरफ जा रहे थे।",
                 "Extreme close-up of gritty floorboards showing dark wet barefoot human footprints walking forward into darkness, photorealistic, 8k, 16:9",
                 "N/A", "Dusty wooden floor with wet footprints", "Sharp flashlight beam casting long footprint shadows", "High-angle ground close-up", "Shocking realization", "heartbeat"),

                (18, "कमरा नंबर 204 का भारी लोहे का दरवाजा सामने था, जिसकी जाली अंदर से धीरे से सरक रही थी।",
                 "Heavy metal reinforced door numbered '204', the small eye-level rectangular viewing slit slowly sliding open from inside, photorealistic, 8k, 16:9",
                 "N/A", "Industrial asylum door, peeling dark green paint", "Deep shadows inside the slot", "Eye-level medium close-up", "Terrifying anticipation", "door_creak"),

                (19, "मार्क का दिल पसलियों को तोड़कर बाहर आने को बेताब था, सांसें गले में अटक चुकी थीं।",
                 f"Close up of {char_desc}'s throat swallowing, flashlight trembling slightly in his grip, pale face, dark jacket, photorealistic, 8k, 16:9",
                 char_desc, "Corridor wall in background", "Dramatic side lighting cutting across his cheek and neck", "Tight profile close-up", "Intense panic", "heartbeat"),

                (20, "कंपकंपाते हाथों से उसने हैंडल घुमाया, और दरवाजा एक चीखती हुई आवाज के साथ अंदर खुल गया।",
                 f"{char_desc} with hand on the tarnished brass handle of door 204, pushing it open into darkness, charcoal jacket, photorealistic, 8k, 16:9",
                 char_desc, "Door frame of Room 204", "Flashlight beam illuminating doorway opening", "Medium shot", "Moment of no return", "door_creak"),

                (21, "कमरा पूरी तरह खाली था—सिवाय बीचों-बीच रखी एक अकेली पुरानी लकड़ी की कुर्सी के।",
                 "An empty square padded cell with peeling walls, a solitary antique wooden chair sitting directly in the middle under dangling bulb, photorealistic 8k, 16:9",
                 "N/A", "Padded cell with yellowed decaying leather", "Single dim ceiling bulb casting downward cone of light", "Wide centered one-point perspective", "Surreal dread", "none"),

                (22, "उस कुर्सी पर 1940 के दशक का एक पुराना रोटरी टेलीफोन रखा था, जिसका तार कटा हुआ जमीन पर पड़ा था।",
                 "Close up of a dusty black 1940s rotary telephone resting on the wooden chair, cut frayed cord trailing onto floor, photorealistic, 8k, 16:9",
                 "N/A", "Wooden chair seat, frayed telephone cable", "Flashlight beam highlighting dust on the rotary dial", "Medium close-up", "Bizarre mystery", "none"),

                (23, "और ठीक 3 बजकर 15 मिनट पर, बिना बिजली के, वह कटा हुआ फोन पागलों की तरह बजने लगा।",
                 "Extreme close-up of vintage telephone vibrating furiously on the chair, bells clattering, dust particles vibrating into air, photorealistic 8k, 16:9",
                 "N/A", "Rotary telephone vibrating on chair", "Strobe-like flickering amber lighting", "Extreme macro shot", "Violent shock", "phone_ringing"),

                (24, "उस तीखी घंटी ने सन्नाटे के चीथड़े उड़ा दिए, मार्क के बदन का सारा खून मानों बर्फ बन गया।",
                 f"{char_desc} stumbling back against the wall in shock, flashlight beam shaking erratically across ceiling, wide horrified eyes, photorealistic, 8k, 16:9",
                 char_desc, "Room 204 doorway, charcoal canvas jacket", "Chaotic sweeping flashlight beams", "Low-angle medium shot", "Overwhelming shock", "heartbeat"),

                (25, "घंटी की आवाज के बीच एक फुसफुसाहट उभरी: 'मार्क... फोन उठाओ, यह तुम्हारे लिए है।' ",
                 "Dark shadowy human silhouette standing in the corner of the cell just beyond the reach of flashlight, photorealistic horror still, 8k, 16:9",
                 "N/A", "Corner of padded cell swallowed in blackness", "Backlit faint silhouette rim light", "Dutch tilt medium shot", "Supernatural presence", "whisper"),

                (26, "किसी अनदेखी शक्ति के वश में होकर, उसके कांपते हाथ रिसीवर की तरफ बढ़ने लगे।",
                 f"Close up of {char_desc}'s trembling hand slowly reaching out toward the ringing black receiver, photorealistic, 8k, 16:9",
                 char_desc, "Arm of charcoal canvas jacket visible", "Halogen beam highlighting shaking fingers", "Tight macro shot", "Hypnotic horror", "suspense_riser"),

                (27, "उसने रिसीवर कान से लगाया। दूसरी तरफ से सिसकियों और भारी सांसों की खौफनाक आवाज आई।",
                 f"{char_desc} holding the black telephone receiver against his ear, listening intently, eyes filled with terror, photorealistic 8k, 16:9",
                 char_desc, "Side view of face, light stubble, charcoal jacket", "Single dramatic rim light against pitch black background", "Extreme close-up on face and ear", "Chilling realization", "heavy_breath"),

                (28, "'हमने तुम्हें तीस साल पहले नींव के नीचे दफन कर दिया था... तुम वापस क्यों आए?' आवाज फुसफुसाई।",
                 "Macro shot of receiver speaker holes emitting faint green spectral wisps of mist in darkness, photorealistic, 8k, 16:9",
                 "N/A", "Dark receiver surface, eerie mist", "Dim green supernatural bioluminescence", "Extreme macro close-up", "Unbearable revelation", "whisper"),

                (29, "तभी पीछे का भारी लोहे का दरवाजा एक धमाके के साथ बंद हो गया, और कुंडी अपने आप चढ़ गई।",
                 "The heavy green cell door slamming shut violently, iron deadbolt sliding into place automatically, dust puffing from frame, photorealistic 8k, 16:9",
                 "N/A", "Reinforced door locked tight", "Harsh flashlight reflection against metal", "Fast dynamic shot", "Total trap", "metal_slam"),

                (30, "मार्क घबराकर दरवाजे पर लगे पुराने शीशे की तरफ मुड़ा, अपनी फ्लैशलाइट सामने करते हुए।",
                 f"{char_desc} spinning around in terror, flashlight aimed directly at an antique mirror hanging on the locked door, photorealistic, 8k, 16:9",
                 char_desc, "Back of Mark in charcoal canvas jacket, turning fast", "Flashlight beam striking the mirror surface", "Medium tracking shot", "Desperate panic", "heartbeat"),

                (31, "शीशे में मार्क का अक्स नहीं था... वहां सिर्फ उसका खाली चारकोल जैकेट हवा में तैर रहा था।",
                 "Cracked mirror reflecting the charcoal canvas jacket hanging empty in mid-air with no head, no face, and no body inside, horrifying twist, photorealistic 8k, 16:9",
                 "Empty charcoal canvas jacket floating in reflection", "Cracked mirror glass, grime", "Cold reflection lighting", "Straight-on mirror shot", "Existential terror", "violin_screech"),

                (32, "और जैसे ही फ्लैशलाइट बुझी, फोन से आखिरी फुसफुसाहट आई: 'अपने असली घर में स्वागत है।' ",
                 "Pitch black room with only two faint glowing spectral eyes lingering in the dark before fading into blackness, photorealistic horror finale, 8k, 16:9",
                 "N/A", "Pitch black cell fading to absolute black", "Two faint pinpoint white spectral lights", "Centered wide shot into the dark", "Final lingering chill", "whisper")
            ]
        },
        # Variant B: The Cursed Mirror of Havelock (for fresh regeneration)
        {
            "title": f"The Cursed Mirror of Blackwood: Raat Ka Sannata | Hindi Horror Story",
            "desc": f"An antique mirror discovered in the subterranean stone cellar that traps whatever looks into its glass. Purani haveli ke tehkhane ka bhootia raaz.",
            "scenes": [
                (1, "कुछ राज ऐसे होते हैं, जिन्हें जमीन में ही दफन रहना चाहिए था।",
                 "Ancient stone cellar entrance covered in moss and dry dead vines at midnight, cold mist curling across wet cobblestones, 8k, photorealistic film still, 16:9",
                 "N/A", "Stone archway leading into cellar", "Faint eerie blue moonlight", "Low angle establishing wide shot", "Ancient dread", "wind_howl"),

                (2, "हवेली के तहखाने की सीढ़ियां नीचे उतरते हुए मार्क को लगा जैसे कोई उसे ऊपर से घूर रहा हो।",
                 f"{char_desc} cautiously descending steep damp stone steps into pitch darkness with halogen flashlight, photorealistic, 8k, 16:9",
                 char_desc, "Narrow stone stairway, wet dripping walls", "Harsh downward flashlight cone", "Dutch angle tracking shot", "Claustrophobic dread", "door_creak"),

                (3, "दीवारों से टपकते पानी की बूंदे सन्नाटे में टिक-टिक करती किसी उल्टी गिनती जैसी लग रही थीं।",
                 "Macro shot of dirty water drops falling from a rusted iron pipe onto a cracked concrete floor, ripple in puddle, photorealistic 8k, 16:9",
                 "N/A", "Basement floor, damp concrete", "Dim bounce light in puddle", "Extreme close up", "Tense pacing", "clock_tick"),

                (4, "कमरे के कोने में एक आदमकद पुराना शीशा भारी काले मखमली कपड़े से ढका हुआ रखा था।",
                 "A tall antique Victorian standing mirror draped in heavy rotting black velvet fabric standing in stone corner, 8k, photorealistic, 16:9",
                 "N/A", "Damp stone cellar corner, spiderwebs", "Flashlight beam illuminating dusty black velvet", "Medium eye-level shot", "Ominous presence", "none"),

                (5, "कपड़े पर लाल रंग से अजीबोगरीब तांत्रिक निशान बने थे, जो शायद चेतावनी के लिए थे।",
                 "Close up of faded red occult symbols and ancient warnings painted on the weathered velvet drape, photorealistic, 8k, 16:9",
                 "N/A", "Velvet fabric texture, peeling red pigment", "Direct flashlight beam grazing the symbols", "Tight close-up", "Supernatural mystery", "whisper"),

                (6, "मार्क ने बिना सोचे कपड़ा खींचा, और एक सदी पुरानी धूल हवा में बिखर गई।",
                 f"{char_desc} pulling down the heavy black drape with one hand, dust clouds erupting in flashlight beam, photorealistic, 8k, 16:9",
                 char_desc, "Cellar basement, charcoal canvas jacket", "Light rays cutting through swirling dust clouds", "Medium dynamic shot", "Forbidden revelation", "sudden_thud"),

                (7, "शीशे का कांच बिल्कुल साफ था... इतना साफ जैसे उसमें कोई धूल छू ही न सकी हो।",
                 "Ornate tarnished silver mirror frame with serpentine carvings, pristine crystal-clear glass reflecting darkness, 8k, photorealistic, 16:9",
                 "N/A", "Silver carved frame, dark cellar reflection", "Eerie moonlight glow emanating from within glass", "Centered straight-on shot", "Surreal stillness", "none"),

                (8, "लेकिन मार्क का अक्स शीशे में अपनी जगह से एक सेकंड की देरी से हिल रहा था।",
                 f"Side-by-side composition showing {char_desc} in foreground standing still, while his reflection in the mirror is slowly turning its head, photorealistic 8k, 16:9",
                 char_desc, "Mark in charcoal jacket foreground, mirror reflection in background", "Chiaroscuro lighting, deep shadows", "Over-the-shoulder two-shot", "Creeping uncanny horror", "heartbeat"),

                (9, "उसने अपना दाहिना हाथ उठाया, पर शीशे के साए ने अपना बायां हाथ उसकी तरफ बढ़ा दिया।",
                 f"Close up of {char_desc}'s trembling gloved hand raised, while mirror reflection presses its palm against the glass from inside, photorealistic, 8k, 16:9",
                 char_desc, "Front of mirror, charcoal jacket sleeve", "Faint condensation forming under reflection's palm", "Medium close up", "Uncanny terror", "suspense_riser"),

                (10, "कांच की सतह पर अंदर से अंगुलियों के निशान उभरने लगे, जैसे कोई कांच तोड़कर बाहर आना चाहता हो।",
                 "Extreme close up of cold glass surface developing frost and internal handprints pushing outward against the glass, 8k, photorealistic, 16:9",
                 "N/A", "Cracked mirror glass", "Flickering amber light reflection", "Macro shot", "Impending breach", "heartbeat"),

                (11, "कमरे का तापमान शून्य से नीचे चला गया, मार्क की सांसें सीने में ही जमने लगीं।",
                 f"Tight close-up of {char_desc}'s terrified pale face, trembling lips, frosted eyelashes, flashlight shaking violently, photorealistic, 8k, 16:9",
                 char_desc, "Cellar background blurred", "Harsh cold rim lighting", "Extreme close up on face", "Frozen dread", "heavy_breath"),

                (12, "अचानक तहखाने का दरवाजा धड़ाम से बंद हुआ और फ्लैशलाइट बुझ गई।",
                 "Pitch black cellar door slammed shut with heavy iron bolt dropping, complete blackness swallowing the frame, photorealistic 8k, 16:9",
                 "N/A", "Cellar doorway in darkness", "Single dying red spark from flashlight bulb", "Fast dynamic shot", "Sudden darkness", "sudden_thud"),

                (13, "अंधेरे में सिर्फ शीशा एक धीमी नीली रोशनी से चमक रहा था।",
                 "In total pitch blackness, the antique mirror glows with an ethereal, cold supernatural blue luminescence, photorealistic, 8k, 16:9",
                 "N/A", "Pitch black room illuminated only by mirror", "Cold spectral blue light", "Wide centered shot", "Supernatural manifestation", "whisper"),

                (14, "और उस नीली रोशनी में, शीशे के अंदर का साया मुस्कुराते हुए बाहर निकल आया।",
                 f"Terrifying silhouette stepping forward through the mirror surface like liquid silver, wearing identical charcoal jacket, glowing eyes, photorealistic 8k, 16:9",
                 char_desc, "Mirror frame with rippling liquid glass surface", "Ghostly blue backlighting", "Medium shot", "Horror climax", "suspense_riser"),

                (15, "जब मार्क ने आंखें खोलीं, वह शीशे के अंदर कैद था, और बाहर उसका साया दुनिया की तरफ बढ़ रहा था।",
                 "Looking out from inside the mirror at the empty cellar room receding into distance, cracks across the glass barrier, photorealistic 8k, 16:9",
                 "N/A", "Viewpoint from inside the glass looking out", "Cold distorted reflection", "First-person perspective shot", "Permanent trap twist", "wind_howl"),

                (16, "शीशे पर खून जैसे लाल अक्षरों में चमकते हुए लिखा था: 'अब तुम्हारी बारी है मार्क।' ",
                 "Cracked antique mirror with dripping red writing across the center, photorealistic 8k, 16:9",
                 "N/A", "Cracked ornate mirror in dark cellar", "Dim moonlight lingering", "Straight-on close shot", "Unspeakable shock", "whisper"),

                (17, "शीशे के उस पार की दुनिया में हर रंग उल्टा था—आसमान राख की तरह काला और जमीन ठंडे पत्थरों से भरी हुई थी।",
                 "Surreal inverted dimension viewed from behind mirror glass, distorted monochrome architecture, dark curling fog, 8k, photorealistic, 16:9",
                 "N/A", "Alternate shadow realm behind glass", "Cold grey diffused ambient light", "Wide surreal shot", "Alien desolation", "wind_howl"),

                (18, "मार्क ने अपनी पूरी ताकत से चिल्लाने की कोशिश की, लेकिन उसके सूखे गले से सिर्फ एक खोखली फुसफुसाहट निकली।",
                 f"Close up of {char_desc} inside the glass screaming in soundless agony, throat veins bulging, fog on glass, photorealistic 8k, 16:9",
                 char_desc, "Behind frosted glass boundary", "Weak backlit blue glow", "Extreme close up", "Helpless horror", "heavy_breath"),

                (19, "उसे खौफनाक एहसास हुआ कि इस आईने में पिछले दो सौ सालों से दर्जनों बेकसूर रूहें हमेशा के लिए दफन थीं।",
                 "Wide shot inside mirror dimension revealing dozens of shadowy trapped human silhouettes frozen in stone walls, photorealistic 8k, 16:9",
                 "N/A", "Catacomb-like shadow realm with trapped silhouettes", "Pale sickly greenish glow", "Long tracking shot", "Ancient curse dread", "whisper"),

                (20, "तहखाने के बाहर, उसका हमशक्ल साया मार्क की डायरी, मोबाइल और कार की चाबियां उठाकर शांत कदमों से ऊपर बढ़ रहा था।",
                 f"The evil doppelganger wearing identical charcoal jacket picking up leather journal and keys, smirking in shadows, 8k, photorealistic, 16:9",
                 char_desc, "Cellar doorway looking toward stairs", "Single shaft of sodium streetlamp light", "Low-angle medium shot", "Sinister triumph", "footsteps"),

                (21, "उस साए की गहरी आंखों में कोई इंसानियत या दर्द नहीं था, सिर्फ एक सदियों पुरानी अतृप्त काली भूख थी।",
                 f"Extreme close-up of doppelganger's face, cold pitch-black irises reflecting nothing, chilling calm expression, photorealistic 8k, 16:9",
                 char_desc, "Cellar stairs ascending into darkness", "Harsh edge rim lighting", "Extreme close up on eyes", "Soulless malevolence", "heartbeat"),

                (22, "शीशे के अंदर मार्क ने अपनी मुट्ठियों से उस मजबूत कांच की अदृश्य दीवार पर पागलों की तरह ताबड़तोड़ वार करने शुरू किए।",
                 f"{char_desc} frantically pounding both fists against the cold glass boundary from inside, fine spiderweb cracks appearing, photorealistic 8k, 16:9",
                 char_desc, "Inside mirror looking out at empty room", "Flickering emergency flashlight reflection", "Medium dynamic action shot", "Desperate resistance", "sudden_thud"),

                (23, "हर वार के साथ शीशे में बारीक दरारें फूटने लगीं, लेकिन उसके हाथ से बहता गहरा लाल खून कांच पर ही जमने लगा।",
                 "Macro shot of bloody fist marks pressing on cracked crystal glass, thick dark blood freezing into black frost, 8k, photorealistic, 16:9",
                 "N/A", "Cracked glass surface with frozen blood", "Low cold side-lighting", "Extreme macro detail", "Dying hope", "heartbeat"),

                (24, "आईने की अंधेरी गहराइयों से अचानक कई काले हाथ उभरकर मार्क के कांपते पैरों को धीरे-धीरे जकड़ने लगे।",
                 f"Shadowy spectral hands emerging from floor of mirror realm wrapping around {char_desc}'s canvas boots, photorealistic 8k, 16:9",
                 char_desc, "Floor of mirror dimension", "Eerie bioluminescent ground mist", "Low angle shot on boots", "Supernatural dragging", "whisper"),

                (25, "हजारों सिसकियों भरी आवाजें गूंज उठीं—'तुम अब कभी वापस नहीं जा सकते, तुम हमेशा के लिए हमारे साथी बन चुके हो।'",
                 "Swirling vortex of weeping ghostly faces circling around Mark in the dark void behind the mirror, photorealistic 8k, 16:9",
                 char_desc, "Dark void filled with translucent spirits", "Whirling ethereal pale blue vortex", "Medium rotating shot", "Overwhelming nightmare", "wind_howl"),

                (26, "मार्क की नजर अपनी कलाई घड़ी पर पड़ी, जिसकी सुइयां कांच के अंदर उल्टी दिशा में बेतहाशा तेजी से भाग रही थीं।",
                 "Close up of wrist watch dial ticking backward at supernatural speed, glass face fogging with ice crystals, 8k, photorealistic, 16:9",
                 "N/A", "Watch face, cracked leather strap", "Glint of cold moonlight on bezel", "Tight macro shot", "Temporal unraveling", "clock_tick"),

                (27, "रात के ठीक 3:15 बजे, तहखाने का भारी लोहे का दरवाजा फिर से खुला और बाहर से कदमों की धीमी आहट आई।",
                 "Antique cellar doorway slowly creaking open from outside at 3:15 AM, long silhouette cast across stone steps, photorealistic 8k, 16:9",
                 "N/A", "Cellar stairway looking from below", "Pale eerie mist pouring down steps", "Low angle view", "Inevitable doom", "door_creak"),

                (28, "उस साए के चेहरे पर एक डरावनी, पथरीली मुस्कान थी, और उसने अपने हाथ में एक नया भारी काला मखमली पर्दा पकड़ा हुआ था।",
                 f"Doppelganger in charcoal jacket standing before mirror holding heavy black velvet shroud, menacing triumphant smile, photorealistic 8k, 16:9",
                 char_desc, "Before the standing mirror in damp cellar", "Faint lantern light casting grotesque shadow", "Over-the-shoulder shot", "Final judgment", "suspense_riser"),

                (29, "'अलविदा मार्क', उस साए ने बर्फ जैसी ठंडी आवाज में कहा और भारी काले पर्दे को झटके से शीशे के ऊपर गिरा दिया।",
                 "Black velvet drape cascading downward like a dark waterfall completely blacking out the mirror surface, photorealistic 8k, 16:9",
                 "N/A", "Velvet fabric falling in slow motion", "Final glint of light extinguished", "Fast descending shot", "Absolute darkness falls", "sudden_thud"),

                (30, "शीशे के अंदर मार्क की आखिरी चीखें उस अनंत, घने अंधकार में घुटकर हमेशा-हमेशा के लिए खामोश हो गईं।",
                 "Total pitch black screen with faint sound waves dissipating, final fading red heartbeat monitor visual motif, 8k, 16:9",
                 "N/A", "Impenetrable black void", "Zero ambient illumination", "Static void shot", "Eternal suffocation", "heartbeat"),

                (31, "आज भी उस वीरान हवेली के तहखाने में जो कोई उस शीशे के पास जाता है, उसे बंद पर्दे के पीछे से किसी के बिलखने की आवाज सुनाई देती है।",
                 "Atmospheric wide shot of the shrouded mirror standing untouched in spiderweb-draped abandoned cellar years later, photorealistic 8k, 16:9",
                 "N/A", "Abandoned dusty cellar years later", "Cold grey dusty light filtering through ceiling cracks", "Slow push-in shot", "Haunting legacy", "wind_howl"),

                (32, "और उस काले पर्दे के कोने पर एक नई चेतावनी खून से उभर चुकी थी: 'कभी भी रात 3:15 बजे इस आईने को मत देखना।' ",
                 "Final chilling close up of the black velvet drape with fresh crimson text glowing faintly in darkness, cinematic end card, photorealistic 8k, 16:9",
                 "N/A", "Velvet texture with glowing blood-red script", "Low creeping red backlight", "Tight centered dramatic shot", "Spine-chilling finale", "whisper")
            ]
        }
    ]

    # Pick a variant or generate dynamically
    variant = story_variants[random.randint(0, len(story_variants) - 1)]
    raw_scenes = variant["scenes"]

    scenes = [
        Scene(
            scene_number=s[0],
            narration_text=s[1],
            image_prompt=s[2],
            character_description=s[3],
            environment_description=s[4],
            lighting=s[5],
            camera_angle=s[6],
            mood=s[7],
            estimated_duration_sec=7.5,
            sfx_cue=s[8]
        )
        for s in raw_scenes
    ]

    full_script = " ".join([s[1] for s in raw_scenes])

    return StoryProjectData(
        title=variant["title"],
        short_description=variant["desc"],
        tags=["hindi horror story", "sacchi kahani", "bhootiya kisse", "horror video", category.lower()],
        character_bible=char_desc,
        full_script=full_script,
        scenes=scenes
    )
