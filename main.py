import os
import json
import requests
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

def send_telegram_notif(text):
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={"chat_id": ALLOWED_CHAT_ID, "text": text}
    )

def get_latest_telegram_video():
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
    res = requests.get(url).json()
    updates = res.get("result", [])
    print(f"Jumlah pesan ditemukan di antrean Telegram: {len(updates)}")
    
    for update in updates:
        msg = update.get("message", {})
        chat_id = str(msg.get("chat", {}).get("id", ""))
        update_id = update["update_id"]
        print(f"Mengecek pesan ID {update_id} dari Chat ID: {chat_id} (Target: {ALLOWED_CHAT_ID})")
        
        if chat_id != ALLOWED_CHAT_ID:
            print("Chat ID tidak cocok, melewati pesan...")
            continue

        file_id = None
        if "video" in msg:
            file_id = msg["video"]["file_id"]
        elif "document" in msg and msg["document"].get("mime_type", "").startswith("video/"):
            file_id = msg["document"]["file_id"]
            
        if file_id:
            raw_caption = msg.get("caption", "Video menarik hari ini")
            file_info = requests.get(
                f"https://api.telegram.org/bot{BOT_TOKEN}/getFile?file_id={file_id}"
            ).json()
            
            if not file_info.get("ok"):
                send_telegram_notif("⚠️ Gagal mengunduh video: ukuran file melebihi batas 20 MB Bot Telegram.")
                requests.get(f"{url}?offset={update_id + 1}")
                return None, None
                
            file_path = file_info["result"]["file_path"]
            video_bytes = requests.get(
                f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}"
            ).content
            
            with open("video_temp.mp4", "wb") as f:
                f.write(video_bytes)
                
            requests.get(f"{url}?offset={update_id + 1}")
            return "video_temp.mp4", raw_caption
            
    return None, None

def generate_metadata(topic):
    prompt = f"""
    Buatkan metadata SEO untuk video YouTube Shorts berdasarkan topik: '{topic}'.
    Balas HANYA dengan format JSON valid tanpa backtick atau teks tambahan:
    {{"title": "Judul menarik maksimal 70 karakter", "description": "Deskripsi singkat 2 kalimat + 3 hashtag relevan", "tags": ["shorts", "viral", "konten"]}}
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    clean_text = response.text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(clean_text)

def upload_to_youtube(video_path, metadata):
    creds = Credentials(
        token=None,
        refresh_token=YT_REFRESH_TOKEN,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=YT_CLIENT_ID,
        client_secret=YT_CLIENT_SECRET
    )
    youtube = build("youtube", "v3", credentials=creds)
    
    body = {
        "snippet": {
            "title": metadata.get("title", "Video Baru")[:95],
            "description": metadata.get("description", ""),
            "tags": metadata.get("tags", ["shorts"]),
            "categoryId": "22"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }
    
    media = MediaFileUpload(video_path, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    return response["id"]

if __name__ == "__main__":
    video_file, caption = get_latest_telegram_video()
    if video_file:
        send_telegram_notif("⏳ Video diterima! AI sedang meracik judul & mengupload ke YouTube...")
        try:
            meta = generate_metadata(caption)
            video_id = upload_to_youtube(video_file, meta)
            yt_link = f"https://youtube.com/shorts/{video_id}"
            send_telegram_notif(
                f"✅ Berhasil upload ke YouTube!\n\n"
                f"📌 Judul: {meta['title']}\n"
                f"🔗 Link: {yt_link}"
            )
        except Exception as e:
            print(f"ERROR UPLOAD: {str(e)}")
            send_telegram_notif(f"❌ Terjadi error saat upload: {str(e)}")
    else:
        print("Tidak ada antrean video baru di Telegram.")
