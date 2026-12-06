import os
import requests
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
ALLOWED_CHAT_ID = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()

YT_CLIENT_ID = os.environ["YT_CLIENT_ID"].strip()
YT_CLIENT_SECRET = os.environ["YT_CLIENT_SECRET"].strip()
YT_REFRESH_TOKEN = os.environ["YT_REFRESH_TOKEN"].strip()

# ==============================================================================
# PENGATURAN KHUSUS CHANNEL FABEL & DONGENG ANAK INDONESIA
# ==============================================================================
NICHE_CHANNEL = (
    "Cerita fabel hewan (seperti kancil, kura-kura, semut, gajah, kelinci, burung hantu, "
    "atau hewan nusantara lainnya) dan dongeng anak Indonesia berdurasi 35-45 detik "
    "dengan alur cerita seru, ramah anak, bebas kekerasan, dan memiliki pesan moral positif yang jelas."
)
GAYA_BAHASA = (
    "Ceria, hangat, ekspresif seperti pendongeng anak (storyteller), kalimat pendek dan berirama "
    "agar mudah dibacakan untuk voice-over serta mudah dipahami anak-anak Indonesia."
)
TARGET_AUDIENS = "Anak-anak usia 3-10 tahun dan orang tua di Indonesia yang mencari tontonan edukatif."
# ==============================================================================

client = genai.Client(api_key=GEMINI_KEY)

def send_telegram_long(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        chunk = text[i:i+4000]
        requests.post(url, json={"chat_id": ALLOWED_CHAT_ID, "text": chunk})

def get_recent_channel_videos():
    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET
    )
    youtube = build("youtube", "v3", credentials=creds)

    ch_res = youtube.channels().list(part="contentDetails,snippet", mine=True).execute()
    items = ch_res.get("items", [])
    if not items:
        return "Channel baru (belum ada riwayat video)."

    channel_title = items[0]["snippet"]["title"]
    uploads_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    pl_res = youtube.playlistItems().list(
        part="contentDetails",
        playlistId=uploads_id,
        maxResults=10
    ).execute()

    video_ids = [item["contentDetails"]["videoId"] for item in pl_res.get("items", [])]
    if not video_ids:
        return f"Nama Channel: {channel_title} (belum ada video terunggah)."

    vid_res = youtube.videos().list(
        part="snippet,statistics",
        id=",".join(video_ids)
    ).execute()

    summary_lines = [f"Nama Channel: {channel_title}", "10 Video Terakhir & Performanya:"]
    for v in vid_res.get("items", []):
        title = v["snippet"]["title"]
        views = v["statistics"].get("viewCount", "0")
        likes = v["statistics"].get("likeCount", "0")
        summary_lines.append(f"- {title} ({views} views, {likes} likes)")

    return "\n".join(summary_lines)

def generate_daily_ideas(channel_context):
    prompt = f"""
    Kamu adalah Creative Director & Penulis Naskah Dongeng Anak spesialis YouTube Shorts.
    Berikut riwayat channel YouTube klienmu:
    {channel_context}

    SPESIFIKASI WAJIB:
    - Niche Utama: {NICHE_CHANNEL}
    - Gaya Bahasa Voice-Over: {GAYA_BAHASA}
    - Target Audiens: {TARGET_AUDIENS}

    Tugasmu:
    1. Analisis singkat (2 kalimat) karakter hewan atau tema cerita apa yang paling menarik untuk diangkat hari ini tanpa mengulang judul dari riwayat channel di atas.
    2. Buatkan 3 IDE CERITA FABEL BARU beserta NASKAH VOICE-OVER SIAP REKAM (durasi 35-45 detik) dan PROMPT VISUAL 3D PIXAR-STYLE (bahasa Inggris) per adegan agar mudah dibuat gambar/animasinya.

    Gunakan format teks bersih tanpa tanda ** atau ### agar rapi dibaca di Telegram:

    📊 ANALISIS CERITA HARI INI:
    [Tulis analisis 2 kalimat]

    ━━━━━━━━━━━━━━━━━━━━
    🐾 CERITA 1: [Judul Fabel Menarik]
    ✨ Pesan Moral: [1 kalimat nilai kebaikan yang diajarkan]
    🎣 Hook Pembuka (0-3 detik): "[Kalimat pembuka seru yang memancing rasa penasaran anak]"
    🎙️ Naskah Voice-Over Lengkap: "[Tulis naskah dongeng utuh dari awal, konflik kecil, penyelesaian, sampai pesan moral]"
    🎨 Prompt Visual Animasi (3 Adegan):
    - Adegan 1 (Awal): [Prompt gambar bahasa Inggris gaya 3D Pixar cute animal illustration, vertical 9:16]
    - Adegan 2 (Konflik): [Prompt gambar bahasa Inggris gaya 3D Pixar cute animal illustration, vertical 9:16]
    - Adegan 3 (Akhir Bahagia): [Prompt gambar bahasa Inggris gaya 3D Pixar cute animal illustration, vertical 9:16]
    📝 Caption Telegram (untuk dikirim ke bot uploader): [Judul singkat cerita fabel + pesan moral]

    (Ulangi format yang sama persis untuk CERITA 2 dan CERITA 3)
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text.strip()

if __name__ == "__main__":
    print("Mengambil data performa video terbaru dari YouTube...")
    context = get_recent_channel_videos()
    print(context)

    print("Meracik 3 cerita fabel anak & prompt animasi dengan Gemini AI...")
    ideas_report = generate_daily_ideas(context)

    header = "🌅 BRIEFING DONGENG FABEL & SKRIP HARI INI\n\n"
    send_telegram_long(header + ideas_report)
    print("Selesai! 3 ide cerita fabel telah dikirim ke Telegram.")
