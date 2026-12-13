import os
import re
import json
import time
import wave
import math
import subprocess
import requests
from datetime import datetime, timezone
from PIL import Image, ImageDraw, ImageFont
from google import genai
from google.genai import types

# ==================== KONFIGURASI ENVIRONMENT ====================
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
CUSTOM_TOPIC = os.environ.get("CUSTOM_TOPIC", "").strip()

WIDTH, HEIGHT = 1080, 1920
OUTPUT_VIDEO = "shorts_output.mp4"
OUTPUT_AUDIO = "voiceover.wav"
STATUS_FILE = "agent_status.json"


# ==================== UPDATE STATUS STUDIO 3D ====================
def update_agent_status(status: str, action: str, detail: str):
    data = {}
    if os.path.exists(STATUS_FILE):
        try:
            with open(STATUS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}

    data["producer"] = {
        "status": status,
        "action": action,
        "detail": detail,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    if "idea" in data:
        data["idea"]["status"] = "working" if status == "working" else "idle"
        data["idea"]["action"] = "Menulis naskah berintonasi..." if status == "working" else "Jalan santai di ruang riset..."

    with open(STATUS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ==================== 1. PEMBUAT NASKAH BERINTONASI (GEMINI) ====================
def generate_script(client: genai.Client, custom_topic: str = "") -> dict:
    topic_instruction = (
        f'Gunakan topik khusus berikut: "{custom_topic}".'
        if custom_topic
        else "Pilih 1 topik fakta sains, alam, tubuh manusia, atau sejarah unik yang jarang diketahui orang."
    )

    prompt = f"""
Buat 1 naskah video YouTube Shorts Bahasa Indonesia yang menarik dan padat.
{topic_instruction}

ATURAN WAJIB JUDUL:
1. DILARANG memulai judul dengan kata "Rahasia", "Sengaja Disembunyikan", atau "Ternyata".
2. Maksimal 55 karakter dan WAJIB diakhiri #Shorts.

ATURAN WAJIB NARASI (SANGAT PENTING):
1. Setiap kalimat pada field "narration" WAJIB diawali salah satu tag intonasi berikut sesuai emosinya:
   - [curious] : pertanyaan pembuka atau pemancing rasa ingin tahu
   - [excited] : fakta mengejutkan, jawaban utama, atau ajakan like
   - [friendly] : sapaan hangat, ajakan subscribe, atau ajakan komentar
   - [serious] : fakta sejarah penting atau penjelasan inti
   - [calm] : latar belakang cerita yang tenang dan mengalir
   - [thoughtful] : penjelasan proses atau detail cara kerja
   - [amazed] : hasil luar biasa atau skala pencapaian
   - [happy] : kesimpulan positif yang menyenangkan
2. Total 10–13 kalimat pendek (durasi baca 35–48 detik).
3. Contoh gaya yang WAJIB ditiru:
   "[curious] Tahukah kamu kota kecil di Jawa Tengah yang terkenal karena ukirannya? [excited] Namanya Jepara, kota ukir kelas dunia. [friendly] Subscribe dulu, supaya kamu tidak ketinggalan fakta unik lainnya. [serious] Seni ukir kayu di Jepara sudah berkembang sejak ratusan tahun lalu."

Keluarkan HANYA JSON valid tanpa blok markdown:
{{
  "title": "Judul menarik #Shorts",
  "description": "Deskripsi singkat menarik + #Shorts #FaktaUnik #Sains",
  "narration": "Naskah lengkap dengan tag [curious], [excited], dll di awal setiap kalimat",
  "keywords": ["kata kunci 1", "kata kunci 2", "kata kunci 3"]
}}
"""

   response = client.models.generate_content(
        model="gemini-2.5-flash-preview-tts",
        contents=voice_prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Puck"
                    )
                )
            )
        )
    )
    raw_text = response.text.strip()
    raw_text = re.sub(r"^```json\s*|\s*```$", "", raw_text).strip()
    return json.loads(raw_text)


# ==================== 2. GENERATOR SUARA GEMINI AUDIO (GRATIS) ====================
def save_pcm_or_wav(audio_bytes: bytes, out_path: str):
    # Jika output dari Gemini sudah berupa header RIFF/WAV, simpan langsung
    if audio_bytes[:4] == b"RIFF":
        with open(out_path, "wb") as f:
            f.write(audio_bytes)
        return

    # Jika output berupa raw PCM 24kHz mono 16-bit, bungkus menjadi file WAV valid
    with wave.open(out_path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(audio_bytes)


def generate_voiceover_gemini(client: genai.Client, narration_with_tags: str, out_path: str = OUTPUT_AUDIO) -> float:
    voice_prompt = (
        "Bacakan naskah Bahasa Indonesia berikut sebagai narator YouTube Shorts yang energik, jelas, dan alami. "
        "Ikuti perubahan emosi sesuai tag dalam kurung siku [curious], [excited], [friendly], [serious], "
        "[calm], [thoughtful], [amazed], [happy], tetapi JANGAN pernah mengucapkan kata di dalam tanda kurung siku:\n\n"
        f"{narration_with_tags}"
    )

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=voice_prompt,
        config=types.GenerateContentConfig(
            response_modalities=["AUDIO"],
            speech_config=types.SpeechConfig(
                voice_config=types.VoiceConfig(
                    prebuilt_voice_config=types.PrebuiltVoiceConfig(
                        voice_name="Puck"  # Pilihan suara pria energik: Puck, Charon, Fenrir | Wanita: Kore, Aoede
                    )
                )
            )
        )
    )

    part = response.candidates[0].content.parts[0]
    audio_bytes = part.inline_data.data
    save_pcm_or_wav(audio_bytes, out_path)

    # Hitung durasi audio memakai ffprobe
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", out_path
    ]
    duration_str = subprocess.check_output(cmd).decode().strip()
    return float(duration_str)


# ==================== 3. RENDER VISUAL & SUBTITLE VERTIKAL 9:16 ====================
def load_font(size: int):
    font_candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ]
    for path in font_candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def wrap_text(text: str, font, max_width: int, draw: ImageDraw.ImageDraw) -> list:
    words = text.split()
    lines, current = [], ""
    for w in words:
        test = f"{current} {w}".strip()
        bbox = draw.textbbox((0, 0), test, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = w
    if current:
        lines.append(current)
    return lines


def render_video_from_sentences(title: str, clean_narration: str, audio_path: str, total_duration: float, out_mp4: str):
    # Pecah kalimat bersih untuk kartu subtitle dinamis
    sentences = [s.strip() for s in re.split(r'(?<=[.!?])\s+', clean_narration) if s.strip()]
    if not sentences:
        sentences = [clean_narration]

    total_chars = sum(len(s) for s in sentences) or 1
    os.makedirs("frames", exist_ok=True)

    title_font = load_font(44)
    sub_font = load_font(62)
    badge_font = load_font(32)

    palettes = [
        ((15, 23, 42), (30, 58, 138), (56, 189, 248)),
        ((17, 24, 39), (88, 28, 135), (250, 204, 21)),
        ((9, 13, 22), (6, 78, 59), (52, 211, 153)),
        ((24, 24, 27), (124, 45, 18), (251, 146, 60)),
    ]

    concat_lines = []
    clean_title = title.replace("#Shorts", "").strip()

    for idx, sentence in enumerate(sentences):
        seg_duration = max(1.8, (len(sentence) / total_chars) * total_duration)
        c_top, c_bot, accent = palettes[idx % len(palettes)]

        img = Image.new("RGB", (WIDTH, HEIGHT), c_top)
        draw = ImageDraw.Draw(img)

        # Gradien latar vertikal
        for y in range(0, HEIGHT, 4):
            ratio = y / HEIGHT
            r = int(c_top[0] * (1 - ratio) + c_bot[0] * ratio)
            g = int(c_top[1] * (1 - ratio) + c_bot[1] * ratio)
            b = int(c_top[2] * (1 - ratio) + c_bot[2] * ratio)
            draw.rectangle([(0, y), (WIDTH, y + 4)], fill=(r, g, b))

        # Lingkaran aksen dekoratif halus
        draw.ellipse([(140, 420), (940, 1220)], outline=accent, width=6)
        draw.ellipse([(240, 520), (840, 1120)], outline=(255, 255, 255), width=2)

        # Header Topik di bagian atas
        draw.rounded_rectangle([(80, 150), (WIDTH - 80, 290)], radius=28, fill=(15, 23, 42), outline=accent, width=4)
        header_lines = wrap_text(clean_title[:52], title_font, WIDTH - 220, draw)
        hy = 185 if len(header_lines) == 1 else 168
        for hline in header_lines[:2]:
            bbox = draw.textbbox((0, 0), hline, font=title_font)
            hx = (WIDTH - (bbox[2] - bbox[0])) // 2
            draw.text((hx, hy), hline, font=title_font, fill=accent)
            hy += 52

        # Kartu Subtitle Tengah (Teks Bersih Tanpa Tag Emosi)
        lines = wrap_text(sentence, sub_font, WIDTH - 180, draw)
        block_h = len(lines) * 82 + 80
        box_top = (HEIGHT - block_h) // 2 + 40
        draw.rounded_rectangle(
            [(65, box_top), (WIDTH - 65, box_top + block_h)],
            radius=36,
            fill=(10, 15, 28),
            outline=accent,
            width=5
        )

        ty = box_top + 40
        for line in lines:
            bbox = draw.textbbox((0, 0), line, font=sub_font)
            tx = (WIDTH - (bbox[2] - bbox[0])) // 2
            # Bayangan teks agar kontras tinggi
            draw.text((tx + 3, ty + 3), line, font=sub_font, fill=(0, 0, 0))
            draw.text((tx, ty), line, font=sub_font, fill=(248, 250, 252))
            ty += 82

        # Progress bar bagian bawah
        progress = (idx + 1) / len(sentences)
        draw.rounded_rectangle([(120, HEIGHT - 230), (WIDTH - 120, HEIGHT - 208)], radius=10, fill=(51, 65, 85))
        draw.rounded_rectangle(
            [(120, HEIGHT - 230), (120 + int((WIDTH - 240) * progress), HEIGHT - 208)],
            radius=10,
            fill=accent
        )
        draw.text((120, HEIGHT - 280), f"FAKTA UNIK & SAINS • {idx + 1}/{len(sentences)}", font=badge_font, fill=(203, 213, 225))

        frame_path = os.path.abspath(f"frames/slide_{idx:02d}.png")
        img.save(frame_path)
        concat_lines.append(f"file '{frame_path}'\nduration {seg_duration:.3f}")

    # Duplikasi frame terakhir sesuai spesifikasi concat demuxer ffmpeg
    last_frame = os.path.abspath(f"frames/slide_{len(sentences) - 1:02d}.png")
    concat_lines.append(f"file '{last_frame}'")

    with open("slides.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(concat_lines))

    # Gabungkan slide + audio menjadi video MP4 1080x1920 30fps
    ffmpeg_cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0", "-i", "slides.txt",
        "-i", audio_path,
        "-vf", "scale=1080:1920,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-r", "30",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest",
        out_mp4
    ]
    subprocess.run(ffmpeg_cmd, check=True)


# ==================== 4. KIRIM VIDEO KE TELEGRAM ====================
def send_to_telegram(video_path: str, title: str, description: str):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        raise RuntimeError("TELEGRAM_BOT_TOKEN atau TELEGRAM_CHAT_ID belum diatur di Secrets GitHub.")

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendVideo"
    caption = f"{title}\n\n{description}"[:1000]

    with open(video_path, "rb") as vf:
        resp = requests.post(
            url,
            data={
                "chat_id": TELEGRAM_CHAT_ID,
                "caption": caption,
                "supports_streaming": True
            },
            files={"video": (os.path.basename(video_path), vf, "video/mp4")},
            timeout=180
        )

    result = resp.json()
    if not result.get("ok"):
        raise RuntimeError(f"Gagal mengirim video ke Telegram: {result}")


# ==================== EKSEKUSI UTAMA ====================
def main():
    if not GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY belum diisi pada GitHub Secrets.")

    client = genai.Client(api_key=GEMINI_API_KEY)

    try:
        update_agent_status("working", "Menulis naskah berintonasi...", CUSTOM_TOPIC or "Riset topik otomatis")
        script_data = generate_script(client, CUSTOM_TOPIC)

        title = script_data.get("title", "Fakta Sains Menarik #Shorts").strip()
        if "#Shorts" not in title:
            title = f"{title} #Shorts"
        description = script_data.get("description", f"{title} #FaktaUnik #Sains").strip()
        raw_narration = script_data["narration"].strip()

        # Bersihkan tag [curious], [excited], dll khusus untuk tampilan subtitle di layar
        clean_narration = re.sub(r"\[[a-zA-Z]+\]\s*", "", raw_narration).strip()

        print(f"Judul: {title}")
        print(f"Narasi TTS: {raw_narration}")

        update_agent_status("working", "Merekam suara narasi AI...", title)
        duration = generate_voiceover_gemini(client, raw_narration, OUTPUT_AUDIO)
        print(f"Durasi audio: {duration:.2f} detik")

        update_agent_status("working", "Merender video MP4 9:16...", title)
        render_video_from_sentences(title, clean_narration, OUTPUT_AUDIO, duration, OUTPUT_VIDEO)

        update_agent_status("working", "Mengirim video ke Telegram...", title)
        send_to_telegram(OUTPUT_VIDEO, title, description)

        update_agent_status("success", "Video terkirim ke Telegram!", title)
        print("Selesai! Video berhasil dikirim ke Telegram.")

    except Exception as e:
        update_agent_status("idle", "Gagal memproduksi video", str(e)[:120])
        raise


if __name__ == "__main__":
    main()
