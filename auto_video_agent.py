import os
import io
import json
import time
import asyncio
import edge_tts
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from google import genai
from google.genai import types
from moviepy import ImageClip, AudioFileClip, CompositeVideoClip, concatenate_videoclips
import requests

BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"].strip()
ALLOWED_CHAT_ID = str(os.environ["TELEGRAM_CHAT_ID"]).strip()
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()

client = genai.Client(api_key=GEMINI_KEY)
VOICE_NAME = "id-ID-GadisNeural"


def generate_fabel_storyboard():
    prompt = """
    Kamu adalah Sutradara & Penulis Naskah Dongeng Fabel Anak Indonesia untuk YouTube Shorts (durasi 35-45 detik).
    Buatkan 1 cerita fabel hewan yang seru, lucu, ramah anak, dan memiliki pesan moral positif.
    Pecah cerita menjadi tepat 4 adegan (Hook, Awal Cerita, Konflik, Akhir & Pesan Moral).

    Balas HANYA dalam format JSON murni tanpa markdown (tanpa ```json):
    {
        "title": "Judul Cerita Fabel Singkat",
        "moral": "Pesan moral 1 kalimat",
        "telegram_caption": "Judul cerita fabel + ringkasan 1 kalimat untuk caption YouTube",
        "scenes": [
            {
                "narration": "Kalimat narasi adegan 1 (2 kalimat pendek, ceria).",
                "image_prompt": "Vertical 9:16 3D Pixar style cute animal illustration, [deskripsi karakter & latar dalam bahasa Inggris], bright vibrant colors, children storybook art"
            },
            {
                "narration": "Kalimat narasi adegan 2.",
                "image_prompt": "Vertical 9:16 3D Pixar style cute animal illustration, [deskripsi adegan 2 dalam bahasa Inggris], bright vibrant colors"
            },
            {
                "narration": "Kalimat narasi adegan 3.",
                "image_prompt": "Vertical 9:16 3D Pixar style cute animal illustration, [deskripsi adegan 3 dalam bahasa Inggris], bright vibrant colors"
            },
            {
                "narration": "Kalimat narasi adegan 4 beserta pesan moral penutup.",
                "image_prompt": "Vertical 9:16 3D Pixar style cute animal illustration, [deskripsi akhir bahagia dalam bahasa Inggris], warm lighting"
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
    communicate = edge_tts.Communicate(text, VOICE_NAME, rate="+5%")
    await communicate.save(output_path)


def create_fallback_background(output_path, seed):
    palettes = [
        ((46, 125, 50), (165, 214, 167)),
        ((2, 119, 189), (129, 212, 250)),
        ((239, 108, 0), (255, 204, 128)),
        ((106, 27, 154), (206, 147, 216)),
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
    for attempt in range(2):
        try:
            print(f"Membuat ilustrasi 3D dengan Gemini Flash Image (percobaan {attempt + 1}/2)...")
            response = client.models.generate_content(
                model="gemini-2.5-flash-image",
                contents=[f"{prompt}, vertical portrait 9:16 aspect ratio, no text"],
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                    image_config=types.ImageConfig(aspect_ratio="9:16"),
                ),
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    img = Image.open(io.BytesIO(part.inline_data.data)).convert("RGB")
                    img.save(output_path, "JPEG")
                    return
        except Exception as e:
            print(f"Pembuatan gambar tertunda ({e}), menunggu 5 detik...")
            time.sleep(5)

    print("Menggunakan latar warna gradien cadangan agar video tetap terender...")
    create_fallback_background(output_path, seed)


def create_subtitle_overlay(text, width=1080, height=1920):
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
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
        fill=(0, 0, 0, 165),
    )
    draw.multiline_text((x, y), wrapped_text, font=font, fill=(255, 235, 59, 255), align="center")
    return np.array(img)


def build_video(storyboard, output_video="fabel_shorts_ready.mp4"):
    clips = []
    temp_files = []

    for idx, scene in enumerate(storyboard["scenes"]):
        audio_file = f"scene_{idx}.mp3"
        img_file = f"scene_{idx}.jpg"
        temp_files.extend([audio_file, img_file])

        print(f"Membuat suara & gambar adegan {idx + 1}/4...")
        asyncio.run(create_tts_audio(scene["narration"], audio_file))
        download_scene_image(scene["image_prompt"], img_file, seed=100 + idx)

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
    tg_host = "api.telegram.org/bot"
    url = f"{proto}{tg_host}{BOT_TOKEN}/sendVideo"
    caption = (
        f"🎬 DRAF VIDEO FABEL OTOMATIS SIAP!\n\n"
        f"📖 Judul: {storyboard['title']}\n"
        f"✨ Pesan Moral: {storyboard['moral']}\n\n"
        f"👉 Jika video sudah oke, balas/kirim ulang video ini ke bot dengan caption:\n"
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
    print("1. Menyusun naskah & storyboard fabel...")
    story = generate_fabel_storyboard()

    print("2. Merender video animasi 3D + suara + subtitle...")
    video_file = build_video(story)

    print("3. Mengirim video hasil render ke Telegram...")
    send_video_to_telegram(video_file, story)

    if os.path.exists(video_file):
        os.remove(video_file)
    print("Selesai! Video fabel berhasil dikirim ke Telegram.")
