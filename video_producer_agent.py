import os
import re
import json
import time
import subprocess
import requests
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from status_reporter import update_agent_status

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
ALLOWED_CHAT_ID = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()

ELEVEN_API_KEY = os.environ["ELEVENLABS_API_KEY"].strip()
ELEVEN_VOICE_ID = os.environ["ELEVENLABS_VOICE_ID"].strip()

YT_CLIENT_ID = os.environ["YT_CLIENT_ID"].strip()
YT_CLIENT_SECRET = os.environ["YT_CLIENT_SECRET"].strip()
YT_REFRESH_TOKEN = os.environ["YT_REFRESH_TOKEN"].strip()

SKILL_DIR = "skill-animationytArifin"
FONT_DIR = "package/files"

PROTO = "https://"
TG_HOST = "api.telegram.org"
EL_HOST = "api.elevenlabs.io"
OAUTH_HOST = "oauth2.googleapis.com"

client = genai.Client(api_key=GEMINI_KEY)


def get_recent_titles():
    try:
        creds = Credentials(
            token=None,
            refresh_token=YT_REFRESH_TOKEN,
            token_uri=f"{PROTO}{OAUTH_HOST}/token",
            client_id=YT_CLIENT_ID,
            client_secret=YT_CLIENT_SECRET,
        )
        youtube = build("youtube", "v3", credentials=creds)
        ch = youtube.channels().list(part="contentDetails", mine=True).execute()
        uploads_id = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        pl = youtube.playlistItems().list(part="snippet", playlistId=uploads_id, maxResults=15).execute()
        titles = [it["snippet"]["title"] for it in pl.get("items", [])]
        return "\n".join(f"- {t}" for t in titles) if titles else "Belum ada video."
    except Exception as e:
        print(f"Info riwayat channel dilewati: {e}")
        return "Belum ada riwayat video."


def generate_script_and_reel(recent_titles):
    with open(f"{SKILL_DIR}/SKILL.md", "r", encoding="utf-8") as f:
        skill_rules = f.read()

    prompt = f"""
Kamu adalah kreator utama channel YouTube Shorts "Fakta Unik & Sains Populer" yang menggunakan mesin animasi `skill-animationytArifin`.
Pelajari seluruh aturan dan API dalam dokumentasi SKILL.md berikut dengan sangat teliti:

{skill_rules}

DAFTAR VIDEO TERAKHIR DI CHANNEL (WAJIB PILIH TOPIK FAKTA SAINS BARU YANG BERBEDA):
{recent_titles}

TUGASMU:
1. Pilih 1 topik fakta unik atau sains populer yang sangat mengejutkan, akurat secara ilmiah, dan belum pernah dibahas di daftar di atas.
2. Buat naskah berdurasi target 38 sampai 48 detik (sekitar 100-125 kata tanpa tag, 7 sampai 10 kalimat pendek).
3. Susun:
   - `title`: Judul pendek menarik (tanpa #Shorts, maksimal 55 karakter).
   - `caption`: Ringkasan singkat 1 kalimat untuk caption Telegram/SEO.
   - `tagged_narration`: Satu paragraf narasi lengkap dengan tag emosi ElevenLabs v3 di awal setiap kalimat (contoh: `[curious] Tahukah kamu... [happy] Kalau kamu suka...`). HANYA gunakan tag nada bicara yang diizinkan di SKILL.md!
   - `reel_js`: Kode JavaScript lengkap untuk `reel.js` yang berisi objek `REEL` (dengan `script` bersih tanpa tag `[ ]` yang kata-katanya 100% identik dengan `tagged_narration`, `mood` sesuai tag, `sfxVol: .6`), fungsi bantu latar/properti visual sains yang menarik, serta blok `scene(...)` dan `sfx(...)` untuk setiap kalimat.

ATURAN TEKNIS KRITIS UNTUK `reel_js`:
- Jangan tulis ulang ENGINE atau MODUL KARAKTER; tulis HANYA blok REEL (`const REEL = ...`, fungsi properti, `scene(...)`, `sfx(...)`).
- Pastikan semua kurung kurawal `{{}}`, kurung biasa `()`, dan kurung siku `[]` seimbang dan bebas error sintaks JS.
- Pastikan indeks `s` pada setiap `scene({{ s: ... }})` berurutan naik dari `0` sampai `REEL.script.length - 1`, dan indeks kata `w` pada `T(s, w)` tidak melebihi jumlah kata pada kalimat ke-`s`.
- Pastikan posisi `drawChar` selalu aman (`s: 900, y: 1740` atau `s: 1000, y: 1790`) agar dagu karakter tetap <= 1235 dan tidak menabrak area subtitle (y 1250-1420).
- Gunakan `camFlow` dengan `dir` bergantian (`1` lalu `-1`), serta sertakan properti CTA (`subscribeBtn` + `bell` setelah hook, `loveBtn` di kalimat CTA love, `commentBox` di kalimat terakhir).
- Jangan gunakan gambar eksternal atau URL gambar apa pun; gambar semua properti dengan fungsi kanvas 2D (`circle`, `ellipse`, `rrect`, `poly`, `line`, `icon`, `label`, dll.).

Balas HANYA dalam format JSON murni tanpa markdown ```json:
{{
  "title": "Judul Video",
  "caption": "Ringkasan fakta unik untuk caption",
  "tagged_narration": "[curious] Kalimat pertama... [happy] Kalimat kedua...",
  "reel_js": "const REEL = {{ ... }}; ..."
}}
"""
    models_to_try = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]

    for attempt in range(4):
        model_name = models_to_try[attempt % len(models_to_try)]
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
            )
            raw = response.text.strip()
            raw = re.sub(r"^```json\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            pkg = json.loads(raw)

            with open("reel.js", "w", encoding="utf-8") as f:
                f.write(pkg["reel_js"])

            chk = subprocess.run(["node", "--check", "reel.js"], capture_output=True, text=True)
            if chk.returncode != 0:
                print(f"Sintaks reel.js belum valid (percobaan {attempt + 1}/4): {chk.stderr[:200]}")
                continue

            return pkg
        except Exception as e:
            err_msg = str(e)
            if "503" in err_msg or "UNAVAILABLE" in err_msg or "429" in err_msg:
                print(f"Server {model_name} sibuk (percobaan {attempt + 1}/4), menunggu 15 detik...")
                time.sleep(15)
            else:
                print(f"Percobaan {attempt + 1}/4 gagal: {err_msg[:200]}")
                time.sleep(5)

    raise RuntimeError("Gagal menghasilkan naskah & reel.js valid setelah 4 percobaan.")


def synthesize_elevenlabs_v3(tagged_text, out_mp3):
    url = f"{PROTO}{EL_HOST}/v1/text-to-speech/{ELEVEN_VOICE_ID}"
    headers = {
        "xi-api-key": ELEVEN_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": tagged_text,
        "model_id": "eleven_v3",
        "voice_settings": {
            "stability": 0.5,
            "similarity_boost": 0.75,
        },
    }
    res = requests.post(url, headers=headers, json=payload, timeout=90)
    if res.status_code != 200:
        raise RuntimeError(f"ElevenLabs API error ({res.status_code}): {res.text[:300]}")
    with open(out_mp3, "wb") as f:
        f.write(res.content)
    print(f"Audio ElevenLabs v3 tersimpan: {out_mp3} ({os.path.getsize(out_mp3) / 1024:.1f} KB)")


def run_cmd(cmd):
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.stdout:
        print(res.stdout)
    if res.returncode != 0:
        if res.stderr:
            print("STDERR:", res.stderr)
        raise RuntimeError(f"Perintah gagal ({' '.join(cmd)}): {res.stderr[-400:]}")


def send_video_to_telegram(mp4_path, caption_text):
    url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/sendVideo"
    with open(mp4_path, "rb") as video_file:
        res = requests.post(
            url,
            data={"chat_id": ALLOWED_CHAT_ID, "caption": caption_text, "supports_streaming": True},
            files={"video": video_file},
            timeout=120,
        )
    res.raise_for_status()
    print("Video berhasil dikirim ke antrean bot Telegram!")


def run_production():
    try:
        update_agent_status("producer", "working", "🎬 Meracik Naskah...", "Menyusun naskah & kode adegan animasi stickman.")
        recent = get_recent_titles()
        pkg = generate_script_and_reel(recent)

        title = pkg["title"]
        caption = pkg["caption"]
        tagged_narration = pkg["tagged_narration"]

        update_agent_status("producer", "working", "🎙️ Voice-Over AI...", f"Membuat suara ElevenLabs v3: {title}")
        synthesize_elevenlabs_v3(tagged_narration, "voiceover.mp3")

        update_agent_status("producer", "working", "🎞️ Merender MP4...", f"Merender animasi 1080x1920: {title}")
        run_cmd(["python3", "-I", f"{SKILL_DIR}/scripts/make_html.py", f"{SKILL_DIR}/assets/template.html", "reel.js", "output.html", title])
        run_cmd(["python3", "-I", f"{SKILL_DIR}/scripts/embed.py", "output.html", "vo=voiceover.mp3"])
        run_cmd(["node", f"{SKILL_DIR}/scripts/snap.js", "output.html", "preview.jpg", "scenes"])
        run_cmd(["node", f"{SKILL_DIR}/scripts/render_mp4.js", "output.html", "final_short.mp4", FONT_DIR])

        send_video_to_telegram("final_short.mp4", f"{title} — {caption}")

        update_agent_status(
            "producer",
            "success",
            "Video Siap Tayang!",
            f"Produksi selesai & masuk antrean upload: {title}",
        )
    except Exception as e:
        update_agent_status("producer", "idle", "⚠️ Produksi Gagal", f"Error: {str(e)[:85]}")
        raise e


if __name__ == "__main__":
    run_production()
