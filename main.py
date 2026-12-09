import os
import json
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
from google import genai
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from status_reporter import update_agent_status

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


def ack_telegram_updates(last_update_id):
    url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/getUpdates"
    http.get(url, params={"offset": last_update_id + 1, "timeout": 1}, timeout=15)


def send_telegram_msg(text):
    try:
        url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/sendMessage"
        http.post(url, json={"chat_id": ALLOWED_CHAT_ID, "text": text}, timeout=20)
    except Exception as e:
        print(f"Gagal mengirim notifikasi Telegram: {e}")


def generate_science_seo(topic_caption):
    prompt = f"""
    Kamu adalah pakar SEO YouTube Shorts spesialis konten Fakta Unik, Sains Populer, dan Pengetahuan Umum Indonesia.
    Berdasarkan topik/caption video berikut: "{topic_caption}"

    Buatkan metadata YouTube Shorts yang memancing rasa penasaran tinggi, informatif, dan optimal untuk algoritma pencarian YouTube Indonesia.
    Balas HANYA dalam format JSON murni tanpa markdown (tanpa ```json):
    {{
        "title": "Judul fakta unik yang bikin penasaran maksimal 60 karakter + wajib akhiri dengan #Shorts",
        "description": "Penjelasan singkat fakta menarik 2-3 kalimat yang padat informasi, ajakan komentar ringan, lalu tutup dengan 5 hashtag relevan seperti #FaktaUnik #SainsPopuler #TahukahKamu #Edukasi #Shorts",
        "tags": ["fakta unik", "sains populer", "tahukah kamu", "fakta menarik", "pengetahuan umum", "fakta dunia", "fakta sains", "edukasi", "shorts indonesia", "shorts"]
    }}
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    raw_text = response.text.strip().replace("```json", "").replace("```", "").strip()
    return json.loads(raw_text)


def upload_to_youtube(video_path, seo_data):
    oauth_host = "oauth2.googleapis.com"
    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri=PROTO + oauth_host + "/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET,
    )
    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": seo_data["title"][:100],
            "description": seo_data["description"],
            "tags": seo_data["tags"],
            "categoryId": "27",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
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
        update_agent_status("upload", "idle", "🚀 Upload Agent", "Siaga — belum ada antrean video baru di Telegram.")
        return

    latest_update_id = updates[-1]["update_id"]
    target_update = None
    for upd in reversed(updates):
        msg = upd.get("message", {})
        chat_id = str(msg.get("chat", {}).get("id", ""))
        video = msg.get("video") or msg.get("document")
        if chat_id == ALLOWED_CHAT_ID and video:
            target_update = upd
            break

    if not target_update:
        save_last_offset(latest_update_id)
        ack_telegram_updates(latest_update_id)
        update_agent_status("upload", "idle", "🚀 Upload Agent", "Siaga — menunggu kiriman video berikutnya.")
        print("Tidak ada file video baru dalam pesan masuk.")
        return

    msg = target_update["message"]
    video = msg.get("video") or msg.get("document")
    caption = msg.get("caption", "Fakta unik dan sejarah menarik yang jarang diketahui")
    file_id = video["file_id"]

    try:
        print(f"Mengunduh video terbaru dari Telegram (Caption: {caption})...")
        file_info_url = f"{PROTO}{TG_HOST}/bot{BOT_TOKEN}/getFile?file_id={file_id}"
        file_info = http.get(file_info_url, timeout=20).json()
        file_path = file_info["result"]["file_path"]
        video_url = f"{PROTO}{TG_HOST}/file/bot{BOT_TOKEN}/{file_path}"

        local_filename = f"video_{latest_update_id}.mp4"
        with open(local_filename, "wb") as f:
            f.write(http.get(video_url, timeout=60).content)

        print("Menyusun metadata SEO dengan Gemini AI...")
        seo_data = generate_science_seo(caption)

        print(f"Mengunggah ke YouTube: {seo_data['title']}...")
        video_id = upload_to_youtube(local_filename, seo_data)

        yt_host = "[youtube.com/shorts/](https://youtube.com/shorts/)"
        yt_link = PROTO + yt_host + video_id
        send_telegram_msg(
            f"✅ VIDEO BERHASIL TAYANG!\n\n"
            f"🎬 Judul: {seo_data['title']}\n"
            f"📚 Kategori: Education (Umum)\n"
            f"🔗 Link: {yt_link}"
        )

        update_agent_status(
            "upload",
            "success",
            "Tayang di YouTube!",
            f"Berhasil mengunggah: {seo_data['title']}",
        )

        if os.path.exists(local_filename):
            os.remove(local_filename)

    except Exception as e:
        update_agent_status("upload", "idle", "⚠️ Upload Tertunda", f"Gagal upload: {str(e)[:80]}")
        send_telegram_msg(f"❌ Gagal memproses video:\n{str(e)}")
        raise e
    finally:
        save_last_offset(latest_update_id)
        ack_telegram_updates(latest_update_id)


if __name__ == "__main__":
    process_telegram_queue()
