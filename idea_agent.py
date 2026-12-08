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

PROTO = "https://"
TG_HOST = "api.telegram.org"

# ==============================================================================
# PENGATURAN KHUSUS CHANNEL FAKTA UNIK & SAINS POPULER
# ==============================================================================
NICHE_CHANNEL = (
    "Fakta unik sains populer, fenomena alam semesta, rahasia tubuh manusia, sejarah penemuan, "
    "dan fakta teknologi mengejutkan berdurasi 35-45 detik yang akurat secara ilmiah namun "
    "dikemas dengan alur cerita memancing rasa penasaran."
)
GAYA_BAHASA = (
    "Informatif, enerjik, memicu rasa ingin tahu (curiosity-driven), kalimat padat dan lugas "
    "agar enak didengar saat dibacakan voice-over YouTube Shorts."
)
TARGET_AUDIENS = "Penonton umum di Indonesia (remaja hingga dewasa) yang menyukai wawasan baru dan sains populer."
# ==============================================================================

client = genai.Client(api_key=GEMINI_KEY)


def send_telegram_long(text):
    url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        chunk = text[i:i + 4000]
        requests.post(url, json={"chat_id": ALLOWED_CHAT_ID, "text": chunk})


def get_recent_channel_videos():
    oauth_host = "oauth2.googleapis.com"
    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri=PROTO + oauth_host + "/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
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
        maxResults=10,
    ).execute()

    video_ids = [item["contentDetails"]["videoId"] for item in pl_res.get("items", [])]
    if not video_ids:
        return f"Nama Channel: {channel_title} (belum ada video terunggah)."

    vid_res = youtube.videos().list(
        part="snippet,statistics",
        id=",".join(video_ids),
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
    Kamu adalah Creative Director & Penulis Naskah Konten Sains Populer spesialis YouTube Shorts.
    Berikut riwayat channel YouTube klienmu:
    {channel_context}

    SPESIFIKASI WAJIB:
    - Niche Utama: {NICHE_CHANNEL}
    - Gaya Bahasa Voice-Over: {GAYA_BAHASA}
    - Target Audiens: {TARGET_AUDIENS}

    Tugasmu:
    1. Analisis singkat (2 kalimat) topik sains atau fenomena unik apa yang sedang menarik dan berpotensi viral hari ini tanpa mengulang judul dari riwayat channel di atas.
    2. Buatkan 3 IDE TOPIK FAKTA SAINS BARU beserta NASKAH VOICE-OVER SIAP REKAM (durasi 35-45 detik) dan PROMPT VISUAL SINEMATIK (bahasa Inggris) per adegan agar mudah dibuat gambar/videonya.

    Gunakan format teks bersih tanpa tanda ** atau ### agar rapi dibaca di Telegram:

    📊 ANALISIS TOPIK SAINS HARI INI:
    [Tulis analisis 2 kalimat]

    ━━━━━━━━━━━━━━━━━━━━
    🔬 TOPIK 1: [Judul Fakta Unik Menarik]
    💡 Inti Fakta Ilmiah: [1 kalimat penjelasan ilmiah utama]
    🎣 Hook Pembuka (0-3 detik): "[Pertanyaan atau pernyataan mengejutkan yang menahan penonton scroll]"
    🎙️ Naskah Voice-Over Lengkap: "[Tulis naskah lengkap dari hook, penjelasan ilmiah ringan, fakta tambahan, sampai kalimat penutup]"
    🎨 Prompt Visual Sinematik (3 Adegan):
    - Adegan 1 (Hook): [Prompt gambar bahasa Inggris gaya cinematic realistic / scientific visualization, vertical 9:16]
    - Adegan 2 (Penjelasan): [Prompt gambar bahasa Inggris gaya cinematic macro / 3D scientific render, vertical 9:16]
    - Adegan 3 (Kesimpulan): [Prompt gambar bahasa Inggris gaya cinematic atmospheric lighting, vertical 9:16]
    📝 Caption Telegram (untuk dikirim ke bot uploader): [Judul singkat fakta unik + ringkasan 1 kalimat]

    (Ulangi format yang sama persis untuk TOPIK 2 dan TOPIK 3)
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

    print("Meracik 3 ide fakta unik & sains populer dengan Gemini AI...")
    ideas_report = generate_daily_ideas(context)

    header = "🔬 BRIEFING FAKTA UNIK & SAINS POPULER HARI INI\n\n"
    send_telegram_long(header + ideas_report)
    print("Selesai! 3 ide fakta sains telah dikirim ke Telegram.")
