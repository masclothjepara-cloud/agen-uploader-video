import os
import io
import json
import time
import asyncio
import edge_tts
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from google import genai
from moviepy import ImageClip, AudioFileClip, CompositeVideoClip, concatenate_videoclips
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
ALLOWED_CHAT_ID = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
HF_TOKEN = os.environ.get("HF_TOKEN", "").strip()

client = genai.Client(api_key=GEMINI_KEY)
VOICE_NAME = "id-ID-ArdiNeural"  # Suara narator pria informatif untuk fakta & sains


def generate_science_storyboard():
    prompt = """
    Kamu adalah Kreator Konten Fakta Unik & Sains Populer untuk YouTube Shorts Indonesia (durasi 35-45 detik).
    Buatkan 1 topik fakta unik sains, alam semesta, tubuh manusia, sejarah sains, atau teknologi yang mengejutkan namun akurat secara ilmiah.
    Pecah skrip menjadi tepat 4 adegan (1: Hook Pertanyaan Mengejutkan, 2: Penjelasan Ilmiah Utama, 3: Fakta Tambahan Tak Terduga, 4: Kesimpulan Singkat).

    Balas HANYA dalam format JSON murni tanpa markdown (tanpa ```json):
    {
        "title": "Judul Fakta Unik Singkat",
        "fact_summary": "Inti fakta ilmiah dalam 1 kalimat",
        "telegram_caption": "Judul fakta unik + ringkasan 1 kalimat untuk caption YouTube",
        "scenes": [
            {
                "narration": "Kalimat hook pembuka yang langsung memancing rasa penasaran penonton (maksimal 2 kalimat).",
                "image_prompt": "Cinematic realistic photography, dramatic lighting, [deskripsi visual adegan 1 dalam bahasa Inggris], ultra detailed, 8k, vertical 9:16"
            },
            {
                "narration": "Penjelasan ilmiah dengan bahasa sederhana yang mudah dipahami semua umur.",
                "image_prompt": "Cinematic scientific visualization, [deskripsi visual adegan 2 dalam bahasa Inggris], vivid colors, ultra detailed, vertical 9:16"
            },
            {
                "narration": "Fakta lanjutan atau perbandingan menarik yang membuat penonton takjub.",
                "image_prompt": "Cinematic macro photography, [deskripsi visual adegan 3 dalam bahasa Inggris], dramatic studio lighting, vertical 9:16"
            },
            {
                "narration": "Kalimat penutup yang berkesan dan mengajak penonton berkomentar.",
                "image_prompt": "Cinematic wide shot, [deskripsi visual penutup dalam bahasa Inggris], atmospheric lighting, vertical 9:16"
            }
        ]
    }
    """
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
    )
    raw = response.text.strip().replace("```json", "").replace("```", "").strip()
    return json.loads(raw)


async def create_tts_audio(text, output_path):
    communicate = edge_tts.Communicate(text, VOICE_NAME, rate="+6%")
    await communicate.save(output_path)


def create_fallback_background(output_path, seed):
    palettes = [
        ((15, 32, 39), (44, 83, 100)),
        ((20, 30, 48), (36, 59, 85)),
        ((44, 62, 80), (76, 161, 175)),
        ((35, 37, 38), (65, 67, 69)),
    ]
    top_c, bot_c = palettes[seed % len(palettes)]
    img = Image.new("RGB", (1080, 1920))
    draw = ImageDraw.Draw(img)
    for y in range(1920):
        ratio = y / 1920
        r = int(top_c[0] * (1 - ratio) + bot_c[0] * ratio)
        g = int(top_c[1] * (1 - ratio) + bot_c[1] * ratio)
        b = int(top_c[2] * (1 - ratio) + bot_c[2] * ratio)
        draw.line([(0, y), (1080, y)], fill=(r, g, b))
    img.save(output_path, "JPEG")


def download_scene_image(prompt, output_path, seed):
    proto = "https://"
    hf_host = "router.huggingface.co/hf-inference/models/black-forest-labs/FLUX.1-schnell"
    api_url = proto + hf_host
    headers = {"Authorization": f"Bearer {HF_TOKEN}"}

    if HF_TOKEN:
        for attempt in range(3):
            try:
                print(f"Membuat visual sains dengan FLUX.1-schnell (percobaan {attempt + 1}/3)...")
                res = requests.post(
                    api_url,
                    headers=headers,
                    json={"inputs": f"{prompt}, vertical 9:16 portrait, cinematic realistic, no text, no watermark"},
                    timeout=90,
                )
                if res.status_code == 200 and len(res.content) > 5000:
                    img = Image.open(io.BytesIO(res.content)).convert("RGB")
                    img = img.resize((1080, 1920), Image.Resampling.LANCZOS)
                    img.save(output_path, "JPEG")
                    return
                print(f"Status Hugging Face {res.status_code}: {res.text[:120]}")
            except Exception as e:
                print(f"Pembuatan gambar tertunda ({e}), menunggu 8 detik...")
            time.sleep(8)
    else:
        print("HF_TOKEN belum terpasang di GitHub Secrets, menggunakan latar gradien gelap...")

    create_fallback_background(output_path, seed)


def create_subtitle_overlay(text, width=1080, height=1920):
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
    except Exception:
        font = ImageFont.load_default()

    words = text.split()
    lines, current_line = [], []
    for w in words:
        if len(" ".join(current_line + [w])) <= 26:
            current_line.append(w)
        else:
            lines.append(" ".join(current_line))
            current_line = [w]
    if current_line:
        lines.append(" ".join(current_line))

    wrapped_text = "\n".join(lines)
    bbox = draw.multiline_textbbox((0, 0), wrapped_text, font=font, align="center")
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    x = (width - text_w) / 2
    y = height * 0.72

    pad = 24
    draw.rounded_rectangle(
        [x - pad, y - pad, x + text_w + pad, y + text_h + pad],
        radius=20,
        fill=(0, 0, 0, 175),
    )
    draw.multiline_text((x, y), wrapped_text, font=font, fill=(255, 255, 255, 255), align="center")
    return np.array(img)


def build_video(storyboard, output_video="fakta_sains_shorts.mp4"):
    clips = []
    temp_files = []

    for idx, scene in enumerate(storyboard["scenes"]):
        audio_file = f"scene_{idx}.mp3"
        img_file = f"scene_{idx}.jpg"
        temp_files.extend([audio_file, img_file])

        print(f"Membuat suara & visual adegan {idx + 1}/4...")
        asyncio.run(create_tts_audio(scene["narration"], audio_file))
        download_scene_image(scene["image_prompt"], img_file, seed=200 + idx)

        audio_clip = AudioFileClip(audio_file)
        duration = audio_clip.duration + 0.3

        base_img = ImageClip(img_file).resized((1080, 1920)).with_duration(duration)
        zoomed_img = base_img.resized(lambda t: 1 + 0.04 * (t / duration)).with_position("center")

        sub_array = create_subtitle_overlay(scene["narration"])
        sub_clip = ImageClip(sub_array).with_duration(duration)

        scene_clip = CompositeVideoClip([zoomed_img, sub_clip], size=(1080, 1920)).with_audio(audio_clip)
        clips.append(scene_clip)

    print("Menggabungkan seluruh adegan menjadi video MP4...")
    final_video = concatenate_videoclips(clips, method="compose")
    final_video.write_videofile(
        output_video,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        preset="ultrafast",
        threads=4,
    )

    for f in temp_files:
        if os.path.exists(f):
            os.remove(f)

    return output_video


def send_video_to_telegram(video_path, storyboard):
    proto = "https://"
    tg_host = "api.telegram.org"
    url = f"{proto}{tg_host}/bot{BOT_TOKEN}/sendVideo"
    caption = (
        f"🔬 DRAF VIDEO FAKTA & SAINS SIAP!\n\n"
        f"📌 Topik: {storyboard['title']}\n"
        f"💡 Inti Fakta: {storyboard['fact_summary']}\n\n"
        f"👉 Jika video sudah oke, kirim ulang video ini ke bot dengan caption:\n"
        f"{storyboard['telegram_caption']}"
    )
    with open(video_path, "rb") as vid:
        res = requests.post(
            url,
            data={"chat_id": ALLOWED_CHAT_ID, "caption": caption[:1024]},
            files={"video": vid},
            timeout=120,
        )
        res.raise_for_status()


if __name__ == "__main__":
    print("1. Menyusun skrip & storyboard fakta sains...")
    story = generate_science_storyboard()

    print("2. Merender video fakta sains + suara + subtitle...")
    video_file = build_video(story)

    print("3. Mengirim video hasil render ke Telegram...")
    send_video_to_telegram(video_file, story)

    if os.path.exists(video_file):
        os.remove(video_file)
    print("Selesai! Video fakta sains berhasil dikirim ke Telegram.")
