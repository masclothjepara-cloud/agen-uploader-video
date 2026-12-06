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

# Sesuaikan deskripsi niche channel Anda di bawah ini agar ide makin relevan
NICHE_CHANNEL = "Konten kreatif, edukasi ringan, tips praktis, dan storytelling singkat yang menarik untuk audiens Indonesia"

client = genai.Client(api_key=GEMINI_KEY)

def send_telegram_long(text):
    # Memecah pesan otomatis jika lebih dari 4000 karakter agar tidak terpotong Telegram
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
    Kamu adalah Creative Director & Scriptwriter ahli untuk YouTube Shorts.
    Berikut data channel YouTube klienmu:
    {channel_context}

    Fokus Niche Channel: {NICHE_CHANNEL}

    Tugasmu:
    1. Analisis singkat (2 kalimat) pola judul/topik mana yang paling potensial dari riwayat di atas (atau peluang terbaik jika channel masih baru).
    2. Buatkan 3 IDE KONTEN BARU yang segar, berpotensi tinggi viral/FYB di Shorts, beserta DRAF SKRIP SIAP REKAM (durasi 30-45 detik).

    Gunakan format teks rapi tanpa Markdown rumit (tanpa tanda ** atau ###) agar enak dibaca di Telegram:

    📊 ANALISIS SINGKAT:
    [Tulis analisis 2 kalimat]

    ━━━━━━━━━━━━━━━━━━━━
    💡 IDE 1: [Judul Konsep]
    🎣 Hook (0-3 detik): "[Kalimat pembuka yang bikin penonton berhenti scroll]"
    🎙️ Isi Skrip: "[Naskah narasi padat & mengalir]"
    🎬 Visual/Adegan: [Saran tampilan video/B-roll]
    👉 CTA Penutup: "[Ajakan komen/subscribe]"
    📝 Caption Telegram (untuk dikirim ke bot uploader): [1 kalimat topik singkat]

    (Ulangi format yang sama untuk IDE 2 dan IDE 3)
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

    print("Meracik 3 ide konten & draf skrip dengan Gemini AI...")
    ideas_report = generate_daily_ideas(context)

    header = "🌅 BRIEFING IDE KONTEN & SKRIP HARI INI\n\n"
    send_telegram_long(header + ideas_report)
    print("Selesai! Ide konten telah dikirim ke Telegram.")
