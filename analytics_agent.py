import os
import requests
from datetime import datetime, timezone, timedelta
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from status_reporter import update_agent_status

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
ALLOWED_CHAT_ID = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()

YT_CLIENT_ID = os.environ["YT_CLIENT_ID"].strip()
YT_CLIENT_SECRET = os.environ["YT_CLIENT_SECRET"].strip()
YT_REFRESH_TOKEN = os.environ["YT_REFRESH_TOKEN"].strip()

PROTO = "https://"
TG_HOST = "api.telegram.org"

client = genai.Client(api_key=GEMINI_KEY)


def send_telegram_long(text):
    url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/sendMessage"
    for i in range(0, len(text), 4000):
        chunk = text[i:i + 4000]
        requests.post(url, json={"chat_id": ALLOWED_CHAT_ID, "text": chunk}, timeout=20)


def get_channel_analytics_data():
    oauth_host = "oauth2.googleapis.com"
    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri=PROTO + oauth_host + "/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
    )
    youtube = build("youtube", "v3", credentials=creds)

    ch_res = youtube.channels().list(part="snippet,statistics,contentDetails", mine=True).execute()
    items = ch_res.get("items", [])
    if not items:
        return None, "0", "0"

    ch = items[0]
    title = ch["snippet"]["title"]
    stats = ch["statistics"]
    subs = stats.get("subscriberCount", "0")
    total_views = stats.get("viewCount", "0")
    total_videos = stats.get("videoCount", "0")
    uploads_id = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    pl_res = youtube.playlistItems().list(
        part="contentDetails",
        playlistId=uploads_id,
        maxResults=25,
    ).execute()

    video_ids = [item["contentDetails"]["videoId"] for item in pl_res.get("items", [])]
    videos_data = []

    if video_ids:
        vid_res = youtube.videos().list(
            part="snippet,statistics",
            id=",".join(video_ids),
        ).execute()

        wib_tz = timezone(timedelta(hours=7))
        for v in vid_res.get("items", []):
            v_title = v["snippet"]["title"]
            pub_utc = datetime.fromisoformat(v["snippet"]["publishedAt"].replace("Z", "+00:00"))
            pub_wib = pub_utc.astimezone(wib_tz).strftime("%d %b %Y, %H:%M WIB")
            v_stats = v["statistics"]
            views = int(v_stats.get("viewCount", 0))
            likes = int(v_stats.get("likeCount", 0))
            comments = int(v_stats.get("commentCount", 0))
            videos_data.append(
                f"- [{pub_wib}] {v_title} | Views: {views}, Likes: {likes}, Komentar: {comments}"
            )

    report_input = (
        f"Nama Channel: {title}\n"
        f"Total Subscriber: {subs} | Total Views: {total_views} | Total Video: {total_videos}\n\n"
        f"Daftar 25 Video Terakhir & Jam Tayang (WIB):\n"
        + ("\n".join(videos_data) if videos_data else "Belum ada video terunggah.")
    )
    return report_input, subs, total_views


def analyze_performance(raw_data):
    prompt = f"""
    Kamu adalah YouTube Growth Strategist spesialis channel YouTube Shorts bertema Fakta Unik & Sains Populer di Indonesia.
    Berikut data performa terkini dari channel klien:

    {raw_data}

    Buatkan laporan evaluasi mingguan yang ringkas, tajam, dan langsung bisa dipraktikkan.
    Gunakan format teks bersih tanpa tanda ** atau ### agar rapi dibaca di Telegram:

    📈 RINGKASAN PERFORMA CHANNEL
    [Sebutkan total subscriber, total views, dan tren pertumbuhan saat ini dalam 2 kalimat]

    🏆 TOP 3 VIDEO PALING LARIS
    [Urutkan 3 video dengan views tertinggi beserta alasan singkat kenapa judul/topik tersebut menarik perhatian penonton]

    ⏰ ANALISIS JAM TAYANG (06.00 vs 12.00 vs 18.00 WIB)
    [Bandingkan performa video berdasarkan jam upload-nya dan tentukan jam mana yang paling optimal]

    🎯 3 REKOMENDASI TOPIK MINGGU DEPAN
    [Berikan 3 ide topik Fakta Unik & Sains baru yang polanya mirip dengan video terlaris di atas, lengkap dengan contoh judul click-worthy + #Shorts]
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    return response.text.strip()


if __name__ == "__main__":
    print("Mengambil data statistik channel dari YouTube...")
    data, subs, views = get_channel_analytics_data()
    if not data:
        print("Channel tidak ditemukan.")
        exit(0)

    print("Menganalisis performa dan menyusun strategi dengan Gemini AI...")
    analysis = analyze_performance(data)

    header = "📊 LAPORAN EVALUASI MINGGUAN YOUTUBE SHORTS\n━━━━━━━━━━━━━━━━━━━━\n\n"
    send_telegram_long(header + analysis)

    update_agent_status(
        "analytics",
        "success",
        "Laporan Terkirim!",
        f"Evaluasi selesai ({subs} subscriber, {views} total views). Laporan dikirim ke Telegram.",
    )
    print("Selesai! Laporan analisis berhasil dikirim ke Telegram.")
