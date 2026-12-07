import os
import json
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
ALLOWED_CHAT_ID = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()

YT_CLIENT_ID = os.environ["YT_CLIENT_ID"].strip()
YT_CLIENT_SECRET = os.environ["YT_CLIENT_SECRET"].strip()
YT_REFRESH_TOKEN = os.environ["YT_REFRESH_TOKEN"].strip()

client = genai.Client(api_key=GEMINI_KEY)
OFFSET_FILE = "last_update_id.txt"

PROTO = "https://"
TG_HOST = "api.telegram.org"

# Sesi HTTP dengan auto-retry untuk mencegah ConnectionResetError
http = requests.Session()
retries = Retry(total=4, backoff_factor=2, status_forcelist=[429, 500, 502, 503, 504])
http.mount("https://", HTTPAdapter(max_retries=retries))


def get_last_offset():
    if os.path.exists(OFFSET_FILE):
        with open(OFFSET_FILE, "r") as f:
            val = f.read().strip()
            return int(val) if val.isdigit() else None
    return None


def save_last_offset(offset):
    with open(OFFSET_FILE, "w") as f:
        f.write(str(offset))


def send_telegram_msg(text):
    try:
        url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/sendMessage"
        http.post(url, json={"chat_id": ALLOWED_CHAT_ID, "text": text}, timeout=20)
    except Exception as e:
        print(f"Gagal mengirim notifikasi Telegram: {e}")


def generate_fabel_seo(topic_caption):
    prompt = f"""
    Kamu adalah pakar SEO YouTube Shorts spesialis konten Dongeng Fabel & Edukasi Anak Indonesia.
    Berdasarkan topik/caption video berikut: "{topic_caption}"

    Buatkan metadata YouTube Shorts yang ramah anak, menarik bagi orang tua, dan optimal untuk pencarian YouTube Indonesia.
    Balas HANYA dalam format JSON murni tanpa markdown (tanpa ```json):
    {{
        "title": "Judul cerita fabel menarik maksimal 60 karakter + wajib akhiri dengan #Shorts",
        "description": "Ringkasan cerita singkat 2-3 kalimat yang hangat, cantumkan Pesan Moral cerita secara jelas, lalu tutup dengan 5 hashtag relevan seperti #DongengAnak #CeritaFabel #DongengSebelumTidur #AnimasiAnak #Shorts",
        "tags": ["dongeng anak", "cerita fabel", "dongeng anak indonesia", "cerita hewan", "pesan moral", "animasi anak", "dongeng sebelum tidur", "shorts"]
    }}
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    raw_text = response.text.strip().replace("```json", "").replace("```", "").strip()
    return json.loads(raw_text)


def upload_to_youtube(video_path, seo_data):
    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri=f"{PROTO}[oauth2.googleapis.com/token](https://oauth2.googleapis.com/token)",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
    )
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": seo_data["title"][:100],
            "description": seo_data["description"],
            "tags": seo_data["tags"],
            "categoryId": "1",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": True,
        },
    }

    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(
        part="snippet,status",
        body=body,
        media_body=media,
    )

    response = None
    while response is None:
        status, response = request.next_chunk()

    return response["id"]


def process_telegram_queue():
    offset = get_last_offset()
    url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/getUpdates"
    params = {"timeout": 3}
    if offset:
        params["offset"] = offset + 1

    res = http.get(url, params=params, timeout=20).json()
    updates = res.get("result", [])

    if not updates:
        print("Tidak ada antrean video baru di Telegram.")
        return

    for upd in updates:
        update_id = upd["update_id"]
        msg = upd.get("message", {})
        chat_id = str(msg.get("chat", {}).get("id", ""))

        if chat_id != ALLOWED_CHAT_ID:
            save_last_offset(update_id)
            continue

        video = msg.get("video") or msg.get("document")
        if not video:
            save_last_offset(update_id)
            continue

        caption = msg.get("caption", "Dongeng fabel hewan yang penuh pesan moral untuk anak Indonesia")
        file_id = video["file_id"]

        try:
            print(f"Mengunduh video dari Telegram (Caption: {caption})...")
            file_info_url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/getFile?file_id={file_id}"
            file_info = http.get(file_info_url, timeout=20).json()
            file_path = file_info["result"]["file_path"]
            video_url = f"{PROTO}{TG_HOST}/file/bot{BOT_TOKEN}/{file_path}"

            local_filename = f"fabel_{update_id}.mp4"
            with open(local_filename, "wb") as f:
                f.write(http.get(video_url, timeout=60).content)

            print("Menyusun metadata SEO Dongeng Fabel dengan Gemini AI...")
            seo_data = generate_fabel_seo(caption)

            print(f"Mengunggah ke YouTube (Made for Kids): {seo_data['title']}...")
            video_id = upload_to_youtube(local_filename, seo_data)

            yt_link = f"{PROTO}[youtube.com/shorts/](https://youtube.com/shorts/){video_id}"
            send_telegram_msg(
                f"✅ DONGENG FABEL BERHASIL TAYANG!\n\n"
                f"🎬 Judul: {seo_data['title']}\n"
                f"👶 Setelan: Made for Kids (Aktif)\n"
                f"🔗 Link: {yt_link}"
            )

            if os.path.exists(local_filename):
                os.remove(local_filename)

        except Exception as e:
            send_telegram_msg(f"❌ Gagal memproses video fabel:\n{str(e)}")
            raise e
        finally:
            save_last_offset(update_id)


if __name__ == "__main__":
    process_telegram_queue()
