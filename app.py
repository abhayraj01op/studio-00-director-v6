"""AI Studio 00 — Zero-GPU Master Workflow Director & Step-by-Step Studio Guide (Pro v6)
- Runs 100% on CPU (Zero GPU Quota Used!) on both Kaggle & Google Colab
- Tells You Exact Step-by-Step Studio Path (Studio 01 -> 02/03/06 -> 04/05), Which Tab to Open, Which Buttons to Click & What Settings to Use
- Includes CPU-Only vs GPU-Batch Strategy + All 5 AI Influencers + Auto-Saves Ready Script & Prompts to AI_Studio_Master_Hub
"""
import os, re, glob, shutil, zipfile, traceback, subprocess, datetime, time, select
import warnings
warnings.filterwarnings("ignore")

IS_KAGGLE = os.path.isdir("/kaggle/working")
_HUB_BASE = "/kaggle/working/AI_Studio_Master_Hub" if IS_KAGGLE else os.path.abspath("AI_Studio_Master_Hub")

import gradio as gr

HUB = _HUB_BASE
SUBFOLDERS = {
    "faces": "00_reference_faces",
    "ref_voices": "00_reference_voices",
    "scripts": "01_scripts",
    "prompts": "02_visual_prompts",
    "voices": "02_voices",
    "images": "03_images",
    "raw_videos": "04_raw_videos",
    "music": "05_music",
    "captions": "06_captions_hashtags",
    "exports": "07_final_exports",
    "cache": "99_model_cache",
}
for _f in SUBFOLDERS.values():
    os.makedirs(os.path.join(HUB, _f), exist_ok=True)

def _ts():
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

def _err():
    return f"❌ Error Details:\n{traceback.format_exc()}"

# ------------------------------------------------------------------ Google Drive Sync (Colab Native + Kaggle OAuth)
DRIVE = {"mode": None, "gauth": None, "drive": None, "root_id": None, "ids": {}, "colab_dir": None}
SECRETS_PATH = "/kaggle/working/client_secrets.json" if IS_KAGGLE else "client_secrets.json"

def _find_secrets():
    if os.path.exists(SECRETS_PATH):
        return SECRETS_PATH
    for p in glob.glob("/kaggle/input/**/client_secrets*.json", recursive=True):
        shutil.copy(p, SECRETS_PATH)
        return SECRETS_PATH
    return None

def drive_status():
    if DRIVE["mode"] == "colab":
        return "✅ Google Drive Sync: CONNECTED (/content/drive/MyDrive/AI_Studio_Master_Hub) — CPU Mode (0 GPU Used)"
    if DRIVE["drive"]:
        return "✅ Google Drive Sync: LIVE CONNECTED (AI_Studio_Master_Hub) — CPU Mode (0 GPU Used)"
    return "🟢 Running on CPU (0 GPU Quota Used!) | Optional: Connect Google Drive below to auto-sync guides & scripts"

def drive_connect_colab_native():
    try:
        if os.path.isdir("/content/drive/MyDrive"):
            cdir = "/content/drive/MyDrive/AI_Studio_Master_Hub"
            for sub in SUBFOLDERS.values():
                os.makedirs(os.path.join(cdir, sub), exist_ok=True)
            DRIVE["mode"] = "colab"
            DRIVE["colab_dir"] = cdir
            return "✅ Colab Drive Connected! Existing AI_Studio_Master_Hub synced.", drive_status()
        return "ℹ️ Colab par pehle notebook cell me `drive.mount('/content/drive')` chalayein, ya Step 1 & 2 se connect karein.", drive_status()
    except Exception:
        return _err(), drive_status()

def drive_step1(upload):
    try:
        from pydrive2.auth import GoogleAuth
        if upload is not None:
            shutil.copy(upload if isinstance(upload, str) else upload.name, SECRETS_PATH)
        path = _find_secrets()
        if not path:
            return "❌ Pehle `client_secrets.json` upload karein."
        gauth = GoogleAuth(settings={
            "client_config_backend": "file",
            "client_config_file": path,
            "oauth_scope": ["https://www.googleapis.com/auth/drive"],
            "get_refresh_token": True,
        })
        gauth.GetFlow()
        gauth.flow.redirect_uri = "http://localhost"
        url = gauth.GetAuthUrl()
        DRIVE["gauth"] = gauth
        return (
            f"1. **[Is Link par Click Karke Google Sign-In Karein]({url})**\n"
            f"2. Allow dabane ke baad browser ke address bar se poora URL (`http://localhost/?code=...`) copy karke Step 2 me paste karein."
        )
    except Exception:
        return _err()

def _get_or_create(drive, title, parent=None):
    q = f"title='{title}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    q += f" and '{parent}' in parents" if parent else " and 'root' in parents"
    found = drive.ListFile({"q": q}).GetList()
    if found:
        return found[0]["id"]
    meta = {"title": title, "mimeType": "application/vnd.google-apps.folder"}
    if parent:
        meta["parents"] = [{"id": parent}]
    f = drive.CreateFile(meta); f.Upload()
    return f["id"]

def drive_step2(code_or_url):
    try:
        from pydrive2.drive import GoogleDrive
        if DRIVE["gauth"] is None:
            return "❌ Pehle Step 1 chalayein.", drive_status()
        raw = (code_or_url or "").strip()
        if "code=" in raw:
            raw = raw.split("code=")[1].split("&")[0]
        if not raw:
            return "❌ Verification URL ya code khali hai.", drive_status()
        DRIVE["gauth"].Auth(raw)
        drive = GoogleDrive(DRIVE["gauth"])
        root = _get_or_create(drive, "AI_Studio_Master_Hub")
        DRIVE.update(mode="pydrive", drive=drive, root_id=root, ids={k: _get_or_create(drive, v, root) for k, v in SUBFOLDERS.items()})
        return "✅ Google Drive Connected! Existing AI_Studio_Master_Hub folder ready.", drive_status()
    except Exception:
        return _err(), drive_status()

def save_and_sync(local_path, subfolder_key):
    dest_dir = os.path.join(HUB, SUBFOLDERS[subfolder_key])
    if os.path.dirname(os.path.abspath(local_path)) != os.path.abspath(dest_dir):
        dest = os.path.join(dest_dir, os.path.basename(local_path))
        shutil.copy(local_path, dest); local_path = dest
    note = "💾 Saved"
    if DRIVE["mode"] == "colab" and DRIVE["colab_dir"]:
        try:
            shutil.copy(local_path, os.path.join(DRIVE["colab_dir"], SUBFOLDERS[subfolder_key], os.path.basename(local_path)))
            note += " + ☁️ Colab Drive"
        except Exception:
            pass
    elif DRIVE["drive"]:
        try:
            f = DRIVE["drive"].CreateFile({"title": os.path.basename(local_path), "parents": [{"id": DRIVE["ids"][subfolder_key]}]})
            f.SetContentFile(local_path); f.Upload()
            note += " + ☁️ Drive"
        except Exception:
            pass
    return local_path, note

# ------------------------------------------------------------------ Character & Platform Knowledge Base
INFLUENCER_MAP = {
    "None (Faceless / Cartoon / Documentary)": {
        "look": "No fixed human face — scene-driven storytelling",
        "voice": "⚡ Neural — Hindi Male Madhur (ya Hindi Female Swara)",
        "preset": "Custom / Manual",
    },
    "💃 Alina Kapoor (Fashion, Budget Styling & Lifestyle)": {
        "look": "Alina Kapoor, 23-year-old stylish North Indian woman, soft wavy dark hair, pastel chikankari kurti, oxidized jhumkas, sunlit modern Indian cafe, candid selfie portrait",
        "voice": "⚡ Neural — Hindi Female Swara (Preset: Alina Kapoor)",
        "preset": "💃 AI Influencer: Alina Kapoor",
    },
    "💃 Riya Verma (Tech, AI & Smart Productivity)": {
        "look": "Riya Verma, 24-year-old confident Indian woman, neat shoulder-length hair, gold hoop earrings, smart-casual blazer over white tee, modern Bangalore workspace",
        "voice": "⚡ Neural — Hindi Female Ananya (Preset: Riya Verma)",
        "preset": "💃 AI Influencer: Riya Verma",
    },
    "💃 Maya Thapa (Fitness, Wellness & Morning Routine)": {
        "look": "Maya Thapa, 25-year-old athletic Himalayan-Indian woman, high ponytail, glowing natural skin, pastel athleisure set, sunlit balcony with plants",
        "voice": "⚡ Neural — Hindi Female Swara (Preset: Maya Thapa)",
        "preset": "💃 AI Influencer: Maya Thapa",
    },
    "💃 Kiara Mehta (Skincare, Beauty & Honest UGC)": {
        "look": "Kiara Mehta, 24-year-old radiant Indian woman, sleek bun, dewy natural skin, soft beige linen top, bright vanity mirror daylight",
        "voice": "⚡ Neural — Hindi Female Ananya (Preset: Kiara Mehta)",
        "preset": "💃 AI Influencer: Kiara Mehta",
    },
    "💃 Zara Khan (Travel, Street Food & City Diaries)": {
        "look": "Zara Khan, 25-year-old expressive Indian creator, open dark curls, denim jacket over black top, golden-hour heritage street backdrop",
        "voice": "⚡ Neural — Hindi Female Swara (Preset: Zara Khan)",
        "preset": "💃 AI Influencer: Zara Khan",
    },
}

def _humanize_spoken(txt):
    t = re.sub(r"\s+", " ", (txt or "").strip())
    t = re.sub(r"([.!?])\s+", r"\1 ... ", t)
    for cue in ["dekho", "suniyega", "asli baat", "yaar", "ruko", "honestly", "listen"]:
        t = re.sub(rf"\b({re.escape(cue)})\b", r"\1...", t, flags=re.I)
    return re.sub(r"\.{4,}", "...", t)

# ------------------------------------------------------------------ Core Step-by-Step Studio Roadmap Builder
def build_complete_studio_guide(idea, platform, project_type, character_name, language, gpu_mode, need_voice_clone, need_bgm, need_lipsync, extra_notes):
    try:
        topic = (idea or "").strip()
        if not topic:
            return "❌ Pehle apna Video Idea ya Topic likhein!", "", "", None, "❌ Topic khali hai."

        char_info = INFLUENCER_MAP[character_name]
        is_vertical = any(k in platform for k in ["Reels", "Shorts", "TikTok", "Pinterest"])
        aspect_label = "9:16 Vertical (1080x1920)" if is_vertical else "16:9 Horizontal (1920x1080)"
        is_english = "English" in language
        has_gpu = "GPU ON" in gpu_mode

        # 1. Generate Ready Spoken Script
        if is_english:
            raw_script = (
                f"Stop scrolling for 5 seconds... what nobody tells you about {topic} will completely surprise you. "
                f"At first, everything looked ordinary. But once you look closer at the real story behind {topic}, everything changes. "
                f"Save this video and tell me in the comments what you think!"
            )
        else:
            raw_script = (
                f"Ruko! '{topic}' ka yeh asli sach 90% log nahi jaante... "
                f"Dekho, shuruat mein sab kuch bilkul normal lagta hai, par jab aap iske peeche ki asli wajah samajhte ho, toh poora nazariya badal jata hai. "
                f"Asli baat yeh hai ki {extra_notes.strip() if (extra_notes or '').strip() else 'sahi samajh aur smart tarika hi sabse bada fark laata hai'}. "
                f"Is video ko save kar lo aur comment mein apni rai zaroor batana!"
            )
        spoken_script = _humanize_spoken(raw_script)

        # 2. Generate 4 Clean Scene Image Prompts
        if "Cartoon" in project_type:
            style_suffix = "3D Pixar Disney animated movie style, expressive big eyes, warm golden sunlight, vibrant storybook colors, 8k"
        elif "Documentary" in project_type:
            style_suffix = "cinematic documentary film frame, moody dramatic lighting, shallow depth of field, 35mm film grain, 8k"
        elif character_name != "None (Faceless / Cartoon / Documentary)":
            style_suffix = f"{char_info['look']}, candid smartphone/DSLR photo, natural window daylight, authentic skin pores, 35mm lens, 8k"
        else:
            style_suffix = "photorealistic cinematic wide shot, natural lighting, authentic Indian real-world setting, sharp focus, 8k"

        scenes = [
            f"Scene 1 (Hook): Extreme close-up of {topic}, dramatic curiosity expression, {style_suffix}",
            f"Scene 2 (Setup): Medium wide establishing shot showing {topic} in action, {style_suffix}",
            f"Scene 3 (Twist): Emotional reaction and key turning point of {topic}, {style_suffix}",
            f"Scene 4 (Ending): Uplifting final hero shot of {topic}, warm golden light, {style_suffix}",
        ]
        clean_prompts = "\n".join(scenes)

        # 3. Build Ungli-Pakad-Kar Step-by-Step Studio Guide
        voice_step_detail = (
            "• **Voice Engine:** Dropdown me **`🎙️ CLONE MY VOICE (Chatterbox MIT)`** chunein (is par GPU ON chahiye) aur apni saved voice select karein."
            if need_voice_clone else
            f"• **Voice Engine:** Dropdown me **`{char_info['voice']}`** chunein (**Yeh 100% CPU par chalta hai—GPU ki koi zaroorat nahi!**)."
        )

        bgm_step_detail = (
            "\n* **BGM Banana (Optional — GPU Tab):** Studio 01 me **Tab 3 (`Music & Songs`) → Mode A** kholein, mood likhein (e.g. `soft emotional piano and warm bass`), duration `35s` rakhein aur **`Generate Royalty-Free BGM`** dabayein. File apne aap `05_music` folder me save ho jayegi."
            if need_bgm else
            "\n* **BGM:** Agar aapke Drive ke `05_music` folder me pehle se koi BGM rakha hai toh wahi use karein (0 GPU time lagega)."
        )

        if "Cartoon" in project_type:
            visual_studio_choice = "**Studio 03 (`Cartoon & Story Animation` Tab 3)** ya **Studio 02 (`AI Image & Cartoon Studio` Tab 1)**"
        elif "Dubbing" in project_type:
            visual_studio_choice = "**Studio 03 (`AI Video & Audio Dubber` Tab 5)**"
        elif need_lipsync:
            visual_studio_choice = "**Studio 03 (`Face Video & AI Influencers` Tab 2 → Sub-Tab C Lip-Sync)** ya **Studio 02 (Tab 3 Mode C)**"
        else:
            visual_studio_choice = "**Studio 02 (`AI Image & Cartoon Studio` Tab 1)** ya **Studio 06 (`Fast Photo & Wan 2.1 Video`)**"

        gpu_strategy_note = (
            "🟢 **Aapne 'GPU ON' chuna hai:** Aap abhi ek hi GPU session me Studio 01 (agar cloning/BGM chahiye) aur Studio 02/03 chala kar poora video bana sakte hain. Kaam hote hi Kaggle session STOP kar dein taaki weekly 30-hour quota bache."
            if has_gpu else
            "⚡ **ZERO-GPU SMART STRATEGY (Abhi GPU OFF / CPU Mode Hai):**\n"
            "1. Abhi **bina GPU kharch kiye** aap **Step 1 (Audio)** aur **Step 4 (Final Merge & Subtitles — agar purani images hain)** poora kar sakte hain!\n"
            "2. **Step 2 (AI Images/Videos)** ke liye aap is page par banne wale **4 Image Prompts** ko `AI_Studio_Master_Hub/02_visual_prompts` me save kar dein. Jab 4–5 videos ke prompts jama ho jayein, tab **sirf 15 minute ke liye 1 GPU session (Studio 02)** kholein, sabhi images batch me banayein, aur GPU band kar dein!"
        )

        guide_md = f"""## 🗺️ Aapke Project Ka Complete Step-by-Step Studio Roadmap

**🎯 Project:** `{topic}` | **📱 Platform:** `{platform}` (`{aspect_label}`) | **🎭 Character:** `{character_name}`

> {gpu_strategy_note}

---

### 🎙️ STEP 1: Voiceover Audio Banayein (Studio 01 Me Jayein)
1. **Kaunsa Studio Kholein:** **Studio 01 (`Brain & Voice`)** open karein aur upar **`☁️ Google Drive Sync`** se apna `AI_Studio_Master_Hub` connect karein.
2. **Kaunsa Tab Kholein:** **Tab 1 (`1. Voice Cloning & Studio TTS`)** par jayein.
3. **Kya Settings Rakhein:**
   * **1-Click Character Preset:** `{char_info['preset']}` chunein (saari speed/pitch settings apne aap set ho jayengi).
   {voice_step_detail}
4. **Kya Paste Karein:** Right side wale **"Ready Voiceover Script"** box ka text copy karke Studio 01 ke text box me paste karein.
5. **Kaunsa Button Dabayein:** **`🎙️ Generate Studio HQ Voiceover`** dabayein.
   * *Kahan Save Hoga:* Aapki audio file apne aap Drive ke **`02_voices`** folder me save ho jayegi (`voice_..._HQ.wav` aur `.mp3`).{bgm_step_detail}

---

### 🎨 STEP 2: Visuals / Photos / Video Clips Banayein ({visual_studio_choice})
1. **Kaunsa Studio Kholein:** {visual_studio_choice} open karein aur Google Drive connect karein.
2. **Kaunsa Tab Kholein:**
   * **Photos / Scenes ke liye:** **Tab 1** kholein → neeche **`📜 Auto-Generate All Scenes from Studio 00 Prompts`** accordion kholein.
   * **Aspect Ratio:** **`{aspect_label}`** chunein.
   * **Image Engine:** **`SG161222/RealVisXL_V5.0`** (ya fast ke liye `SDXL-Lightning`) chunein.
3. **Kya Load / Paste Karein:**
   * Dropdown **`Pick Studio 00 Clean Prompts (02_visual_prompts)`** me aaj ki saved file chunein aur **`📥 Load Studio 00 Prompts`** dabayein (ya right side ke **4 Scene Prompts** copy-paste karein).
   * *(Optional)* Agar aapne influencer ki master photo `00_reference_faces` me save ki hai, toh **`Consistent Face Lock`** khol kar use select kar lein.
4. **Kaunsa Button Dabayein:** **`🚀 Generate All Scenes Batch`** dabayein.
   * *Kahan Save Hoga:* Saari 4 HD images apne aap **`03_images`** folder me save ho jayengi.
   * *(Optional)* Agar kisi 1 photo ko hilta hua video banana ho, toh **`Send to Video Animator`** daba kar **Tab 3 → Mode B (SVD-XT)** me animate kar lein (`04_raw_videos` me save hoga).

---

### 🎞️ STEP 3: Sabko Jod Kar Final 1080p Video + Subtitles Banayein (Studio 04 ya Studio 02 Tab 4)
*(Note: Yeh step **bina GPU ke CPU par bhi** chal jata hai!)*
1. **Kaunsa Studio Kholein:** **Studio 04 (`Tab 4: Smart Merger`)** ya **Studio 02 (`Tab 4: Viral Auto-Editor Pro`)** kholein.
2. **Kya-Kya Select Karein:**
   * **Images / Videos:** **`03_images`** (aur `04_raw_videos`) ki list me apni 4 generated scenes tick karein.
   * **Voiceover:** **`02_voices`** dropdown me Step 1 me banayi hui apni voice file chunein.
   * **Background Music:** **`05_music`** dropdown me apna BGM chunein (volume `0.18`–`0.22` best rehta hai).
   * **Format & Captions:** **`{aspect_label}`** chunein, **`Smooth Ken Burns Zoom`** aur **`Viral Word-by-Word Yellow Subtitles`** dono tick rakhein.
3. **Kaunsa Button Dabayein:** **`🚀 Render Final 1080p Video (MP4)`** dabayein.
   * *Final Output:* Aapka poora edited, subtitled 1080p video **`07_final_exports`** folder me save ho jayega—seedha download karke **{platform}** par upload karein!

---

### 🚀 STEP 4: Upload Karne Se Pehle Final Checklist
* **Title & Hashtags:** Studio 05 (`Tab 4: Multi-Channel Growth Packager`) ya Studio 00 se copy-paste karein.
* **AI Label:** YouTube Studio / Instagram upload screen par **"Altered or synthetic content"** ON rakhein taaki channel monetization safe rahe.
"""

        # Save Script + Prompts + Guide to Hub
        stamp = _ts()
        guide_file = os.path.join(HUB, SUBFOLDERS["scripts"], f"MASTER_GUIDE_{stamp}.txt")
        with open(guide_file, "w", encoding="utf-8") as f:
            f.write(guide_md + "\n\n" + "=" * 50 + "\n[VOICEOVER SCRIPT]\n" + spoken_script + "\n\n[IMAGE PROMPTS]\n" + clean_prompts)
        saved_g, note = save_and_sync(guide_file, "scripts")

        prompt_file = os.path.join(HUB, SUBFOLDERS["prompts"], f"prompts_{stamp}.txt")
        with open(prompt_file, "w", encoding="utf-8") as f:
            f.write(clean_prompts)
        save_and_sync(prompt_file, "prompts")

        return guide_md, spoken_script, clean_prompts, saved_g, f"✅ Complete Step-by-Step Guide + Script + Prompts Ready! ({note})"
    except Exception:
        return "", "", "", None, _err()

def export_all_zip():
    try:
        zip_path = os.path.join(HUB, SUBFOLDERS["exports"], f"Director_Guides_Pack_{_ts()}.zip")
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for key in ["scripts", "prompts", "captions"]:
                folder = os.path.join(HUB, SUBFOLDERS[key])
                for r, _, files in os.walk(folder):
                    for fn in files:
                        zf.write(os.path.join(r, fn), arcname=os.path.join(SUBFOLDERS[key], fn))
        return zip_path, "📦 Saare Guides, Scripts aur Prompts ek ZIP me download ke liye ready hain!"
    except Exception:
        return None, _err()

# ------------------------------------------------------------------ Dark Gold Pro UI
CSS = """
:root, .dark, body, html, gradio-app, .gradio-container {
  --body-background-fill:#090b10 !important; --background-fill-primary:#111622 !important;
  --background-fill-secondary:#111622 !important; --block-background-fill:#111622 !important;
  --block-border-color:#243049 !important; --input-background-fill:#182030 !important;
  --input-border-color:#2d3b59 !important; --body-text-color:#f8fafc !important;
  --block-label-text-color:#fbbf24 !important; --block-title-text-color:#fbbf24 !important;
  --button-primary-background-fill:#f59e0b !important; --button-primary-text-color:#000000 !important;
  background-color:#090b10 !important; color:#f8fafc !important;
}
.gradio-container .block, .gradio-container .form, .gradio-container .panel { background:#111622 !important; border-color:#243049 !important; }
.gradio-container input, .gradio-container textarea, .gradio-container select { background:#182030 !important; color:#f8fafc !important; border-color:#2d3b59 !important; }
.gradio-container label span { color:#fbbf24 !important; font-weight:600 !important; }
.gradio-container button.primary { background:#f59e0b !important; color:#000000 !important; font-weight:700 !important; }
.gradio-container input[type="checkbox"] { appearance: auto !important; accent-color:#f59e0b !important; width:18px !important; height:18px !important; }
#hdr h1 { color:#fbbf24 !important; margin:0; }
"""

def _studio_theme():
    return gr.themes.Base(primary_hue="amber", neutral_hue="slate").set(
        body_background_fill="#090b10", background_fill_primary="#111622",
        block_background_fill="#111622", input_background_fill="#182030",
        body_text_color="#f8fafc", block_label_text_color="#fbbf24",
        button_primary_background_fill="#f59e0b", button_primary_text_color="#000000",
    )

def build_ui():
    import inspect
    kw = {"title": "AI Studio 00 — Zero-GPU Master Workflow Director (Pro v6)"}
    bp = inspect.signature(gr.Blocks.__init__).parameters
    if "theme" in bp: kw["theme"] = _studio_theme()
    if "css" in bp: kw["css"] = CSS
    with gr.Blocks(**kw) as demo:
        gr.HTML(f"<style>{CSS}</style><script>document.documentElement.classList.add('dark');document.body.classList.add('dark');</script>")
        with gr.Row(elem_id="hdr"):
            gr.Markdown("# 🧭🎬 AI Studio 00 — Zero-GPU Master Workflow Director (Pro v6)\n**100% CPU-Only (0 GPU Quota Used!)** • Apna Idea & Platform dalein → Exact Step-by-Step Studio Guide (`Studio 01 → 02/03 → 04`) + Script + Image Prompts paayein.")

        with gr.Row():
            banner = gr.Textbox(value=drive_status(), show_label=False, interactive=False, scale=3)
            zip_btn = gr.Button("📦 Download All Guides (.ZIP)", variant="secondary", scale=1)
        with gr.Row():
            zip_file = gr.File(label="All Guides & Prompts ZIP")
            zip_msg = gr.Textbox(label="Export Status", interactive=False)
        zip_btn.click(export_all_zip, [], [zip_file, zip_msg])

        with gr.Accordion("☁️ Google Drive Sync — Colab & Kaggle Both (AI_Studio_Master_Hub)", open=False):
            with gr.Row():
                colab_btn = gr.Button("⚡ 1-Click Connect (For Google Colab Users)", variant="secondary")
                colab_msg = gr.Textbox(label="Colab Drive Note", interactive=False, scale=2)
            colab_btn.click(drive_connect_colab_native, [], [colab_msg, banner])
            with gr.Row():
                secrets = gr.File(label="client_secrets.json", file_types=[".json"], height=85)
                with gr.Column():
                    s1 = gr.Button("Step 1: Generate Google Sign-In Link", variant="primary")
                    link = gr.Markdown()
            with gr.Row():
                code = gr.Textbox(label="Step 2: Paste Redirect URL or Code", scale=2)
                s2 = gr.Button("Connect Drive Hub", variant="primary", scale=1)
            dmsg = gr.Textbox(label="Drive status", interactive=False)
            s1.click(drive_step1, secrets, link)
            s2.click(drive_step2, code, [dmsg, banner])

        gr.Markdown("### 📝 Step 1: Apne Project Ki Details Bharein")
        with gr.Row():
            idea_in = gr.Textbox(label="1. Aapka Video Idea / Topic / Kahani", placeholder="e.g. Budget me classy winter outfit kaise pehne, ya Gareeb kisan ka jadui ped...", lines=2, scale=2)
            plat_in = gr.Dropdown(
                ["Instagram Reels (9:16)", "YouTube Shorts (9:16)", "YouTube Long Video (16:9)", "Facebook Reels / Video", "Global Shorts / TikTok (English)"],
                value="Instagram Reels (9:16)",
                label="2. Target Platform",
                scale=1,
            )
        with gr.Row():
            ptype_in = gr.Dropdown(
                ["AI Influencer Reel / UGC", "Kids Moral Cartoon Story (3D/2D)", "Emotional Drama / Suspense Story", "Documentary / Facts Video", "Video Dubbing (Other Language to Hindi)"],
                value="AI Influencer Reel / UGC",
                label="3. Video Category",
            )
            char_in = gr.Dropdown(list(INFLUENCER_MAP.keys()), value="💃 Alina Kapoor (Fashion, Budget Styling & Lifestyle)", label="4. Character / AI Influencer")
            lang_in = gr.Dropdown(["Conversational Hinglish", "Hindi (Devanagari)", "Indian English"], value="Conversational Hinglish", label="5. Language")
        with gr.Row():
            gpu_in = gr.Radio(["⚡ CPU Only (Abhi GPU Nahi Hai — Save Quota)", "🚀 GPU ON (Abhi Images/Videos Bhi Bananay Hain)"], value="⚡ CPU Only (Abhi GPU Nahi Hai — Save Quota)", label="6. Aapke Paas Abhi Kya Available Hai?")
            c_clone = gr.Checkbox(value=False, label="Apni Khud Ki Aawaz Clone Karni Hai")
            c_bgm = gr.Checkbox(value=True, label="Background Music (BGM) Lagana Hai")
            c_lip = gr.Checkbox(value=False, label="Chehre Par Lip-Sync (Bolta Hua Video) Chahiye")
        notes_in = gr.Textbox(label="7. Extra Requirement / Hook / Special Instruction (Optional)", placeholder="e.g. Ending me emotional twist chahiye, ya ₹800 budget mention karna hai...")

        gen_btn = gr.Button("🧭 Generate Complete Step-by-Step Studio Guide + Script + Prompts", variant="primary")

        with gr.Row():
            with gr.Column(scale=2):
                guide_out = gr.Markdown("### 👈 Upar details bhar kar button dabayein—aapka poora Studio-by-Studio guide yahan dikhega.")
            with gr.Column(scale=1):
                vo_out = gr.Textbox(label="🎙️ Ready Voiceover Script (Studio 01 Me Paste Karein)", lines=9)
                pr_out = gr.Textbox(label="🎨 Clean 4-Scene Image Prompts (Studio 02/03 Me Paste Karein)", lines=9)
                dl_file = gr.File(label="Download Complete Guide .TXT")
                st_msg = gr.Textbox(label="Status", interactive=False)

        gen_btn.click(
            build_complete_studio_guide,
            [idea_in, plat_in, ptype_in, char_in, lang_in, gpu_in, c_clone, c_bgm, c_lip, notes_in],
            [guide_out, vo_out, pr_out, dl_file, st_msg],
        )

    return demo

# ------------------------------------------------------------------ Smart Single-Fallback Tunnel
_ACTIVE_TUNNELS = []

def _show_new_tab_banner(url, label="Live Link"):
    print(f"\n====================================================", flush=True)
    print(f"🚀 WORKFLOW DIRECTOR LINK ({label}): {url}", flush=True)
    print(f"====================================================\n", flush=True)
    try:
        from IPython.display import display, HTML
        display(HTML(
            f'<div style="margin:12px 0;padding:16px;background:#111622;border:2px solid #f59e0b;border-radius:12px;font-family:sans-serif;">'
            f'<div style="color:#fbbf24;font-size:15px;font-weight:700;margin-bottom:6px;">🚀 Zero-GPU Master Workflow Director Ready ({label}):</div>'
            f'<a href="{url}" target="_blank" rel="noopener" style="display:inline-block;padding:10px 18px;background:#f59e0b;color:#000000;font-weight:800;font-size:16px;border-radius:8px;text-decoration:none;">👉 Click Here to Open Workflow Director</a>'
            f'<div style="margin-top:8px;color:#38bdf8;font-size:13px;word-break:break-all;">{url}</div>'
            f'</div>'
        ))
    except Exception:
        pass

def _read_proc_for_url(proc, pattern, timeout_sec=22):
    deadline = time.time() + timeout_sec
    buf = ""
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        rlist, _, _ = select.select([proc.stdout], [], [], 0.3)
        if rlist:
            chunk = os.read(proc.stdout.fileno(), 4096).decode("utf-8", errors="ignore")
            if chunk:
                buf += chunk
                m = re.search(pattern, buf)
                if m:
                    return m.group(0)
    return None

def _start_single_fallback_tunnel(port=7860):
    try:
        cf_bin = shutil.which("cloudflared")
        if not cf_bin:
            cf_path = "/kaggle/working/cloudflared" if IS_KAGGLE else os.path.abspath("cloudflared")
            if not os.path.exists(cf_path) or os.path.getsize(cf_path) < 1000000:
                subprocess.run(["curl", "-sL", "-o", cf_path, "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"], timeout=60, check=False)
            if os.path.exists(cf_path) and os.path.getsize(cf_path) > 1000000:
                os.chmod(cf_path, 0o755); cf_bin = cf_path
        if cf_bin:
            proc = subprocess.Popen([cf_bin, "tunnel", "--protocol", "http2", "--edge-ip-version", "4", "--url", f"http://127.0.0.1:{port}", "--no-autoupdate"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            url = _read_proc_for_url(proc, r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", timeout_sec=25)
            if url:
                _ACTIVE_TUNNELS.append(proc); _show_new_tab_banner(url, "Cloudflare Backup"); return url
            proc.terminate()
    except Exception:
        pass
    try:
        proc = subprocess.Popen(["ssh", "-p", "443", "-o", "StrictHostKeyChecking=no", "-o", "ServerAliveInterval=30", "-R", f"0:127.0.0.1:{port}", "a.pinggy.io"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        url = _read_proc_for_url(proc, r"https://[a-zA-Z0-9-]+\.a\.free\.pinggy\.link", timeout_sec=20)
        if url:
            _ACTIVE_TUNNELS.append(proc); _show_new_tab_banner(url, "Pinggy Backup"); return url
        proc.terminate()
    except Exception:
        pass
    return None

def launch_director(share=True, debug=False, port=7860):
    import inspect
    demo = build_ui()
    lp = inspect.signature(demo.launch).parameters
    kw = {}
    if "theme" in lp: kw["theme"] = _studio_theme()
    if "css" in lp: kw["css"] = CSS
    res = None
    try:
        res = demo.launch(share=share, debug=debug, server_name="0.0.0.0", server_port=port, prevent_thread_lock=True, **kw)
    except Exception:
        res = demo.launch(share=False, debug=debug, server_name="0.0.0.0", server_port=port, prevent_thread_lock=True, **kw)

    share_url = getattr(demo, "share_url", None) or (res[2] if isinstance(res, tuple) and len(res) >= 3 else None)
    if share_url and str(share_url).startswith("http"):
        _show_new_tab_banner(share_url, "Gradio Live")
    else:
        _start_single_fallback_tunnel(port=port)
    return res

if __name__ == "__main__":
    launch_director(share=True, debug=False, port=7860)
