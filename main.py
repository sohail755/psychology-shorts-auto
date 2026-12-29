import base64
import json
import os
import subprocess
from io import BytesIO
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image
from sarvamai import SarvamAI

load_dotenv()

OUT_DIR = Path("output")
OUT_DIR.mkdir(exist_ok=True)

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]
SARVAM_API_KEY = os.environ["SARVAM_API_KEY"]
SARVAM_SPEAKER = os.getenv("SARVAM_SPEAKER", "shubh_enhi_ads")
LANGUAGE_CODE = os.getenv("SARVAM_LANG", "en-IN")
TOPIC_SEED = os.getenv(
    "TOPIC_SEED",
    "Ancient Human History & Science Facts (surprising, verified, documentary-style)",
)

gemini_client = genai.Client(api_key=GEMINI_API_KEY)
sarvam_client = SarvamAI(api_subscription_key=SARVAM_API_KEY)

STYLE_PREFIX = (
    "Minimalist 2D stickman documentary illustration, clean black ink line art "
    "on warm off-white parchment background, subtle warm amber highlight, "
    "uncluttered composition, consistent thin stroke weight, vertical 9:16 framing, "
    "no text or watermarks: "
)


def generate_script_and_scenes() -> dict:
    prompt = f"""
Create a 45-60 second YouTube Shorts documentary script about: {TOPIC_SEED}.
Start with a compelling hook in the first 2 seconds.
Return ONLY valid JSON with this exact schema:
{{
  "title": "short catchy YouTube title",
  "description": "brief description with 3 hashtags",
  "scenes": [
    {{
      "narration": "concise voiceover line for this scene",
      "visual": "detailed 2D stickman visual description matching the narration"
    }}
  ]
}}
Generate 5 to 7 scenes. Keep narration clear, engaging, and factually accurate.
If using Hindi or Hinglish, write Indic words in Devanagari script for best TTS quality.
"""
    resp = gemini_client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.7,
        ),
    )
    return json.loads(resp.text)


def synthesize_voiceover(text: str, out_wav: Path) -> Path:
    resp = sarvam_client.text_to_speech.convert(
        text=text[:2500],
        language_code=LANGUAGE_CODE,
        model="bulbul:v4-flash",
        speaker=SARVAM_SPEAKER,
        pace=1.05,
        pitch=0.0,
        loudness=1.1,
        temperature=0.6,
        speech_sample_rate=48000,
    )
    audio_b64 = resp.audios[0]
    out_wav.write_bytes(base64.b64decode(audio_b64))
    return out_wav


def generate_stickman_image(visual_desc: str, out_png: Path) -> Path:
    resp = gemini_client.models.generate_content(
        model="gemini-nano-banana-3",
        contents=STYLE_PREFIX + visual_desc,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
        ),
    )
    for part in resp.candidates[0].content.parts:
        if part.inline_data and part.inline_data.data:
            img = Image.open(BytesIO(part.inline_data.data))
            img.save(out_png)
            return out_png
    raise RuntimeError(f"No image returned for prompt: {visual_desc}")


def render_scene_clip(img_path: Path, wav_path: Path, out_mp4: Path) -> Path:
    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(img_path),
        "-i", str(wav_path),
        "-c:v", "libx264", "-tune", "stillimage",
        "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
        "-c:a", "aac", "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-shortest",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def concat_clips(clips: list[Path], out_mp4: Path) -> Path:
    list_file = OUT_DIR / "concat.txt"
    list_file.write_text("\n".join(f"file '{c.name}'" for c in clips))
    cmd = [
        "ffmpeg", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(list_file),
        "-c", "copy",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True)
    return out_mp4


def main() -> None:
    data = generate_script_and_scenes()
    (OUT_DIR / "script.json").write_text(json.dumps(data, indent=2, ensure_ascii=False))

    scene_clips: list[Path] = []
    for idx, scene in enumerate(data["scenes"], start=1):
        wav = OUT_DIR / f"scene_{idx:02d}.wav"
        png = OUT_DIR / f"scene_{idx:02d}.png"
        mp4 = OUT_DIR / f"scene_{idx:02d}.mp4"

        synthesize_voiceover(scene["narration"], wav)
        generate_stickman_image(scene["visual"], png)
        render_scene_clip(png, wav, mp4)
        scene_clips.append(mp4)

    final_video = OUT_DIR / "final_short.mp4"
    concat_clips(scene_clips, final_video)
    print(f"Done! Created {final_video}")


if __name__ == "__main__":
    main()
---
3. .github/workflows/auto.yml
name: YouTube Stickman Shorts Automation

on:
  schedule:
    - cron: "30 4 * * *" # 10:00 AM IST daily
  workflow_dispatch:
    inputs:
      topic_seed:
        description: "Optional topic override"
        required: false
        default: "Ancient Human History & Science Facts"

jobs:
  build-short:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout repository
        uses: actions/checkout@v4

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Install FFmpeg
        run: sudo apt-get update && sudo apt-get install -y ffmpeg

      - name: Install Python dependencies
        run: pip install -r requirements.txt

      - name: Generate Short video
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
          SARVAM_API_KEY: ${{ secrets.SARVAM_API_KEY }}
          SARVAM_SPEAKER: ${{ secrets.SARVAM_SPEAKER || 'shubh_enhi_ads' }}
          SARVAM_LANG: ${{ vars.SARVAM_LANG || 'en-IN' }}
          TOPIC_SEED: ${{ github.event.inputs.topic_seed || 'Ancient Human History & Science Facts' }}
        run: python main.py

      - name: Upload video artifact
        uses: actions/upload-artifact@v4
        with:
          name: youtube-short-${{ github.run_id }}
          path: |
            output/final_short.mp4
            output/script.json
---
Setup Instructions
Commit main.py, requirements.txt, and .github/workflows/auto.yml to your GitHub repository.
In GitHub, go to Settings → Secrets and variables → Actions and add:
GEMINI_API_KEY (Secret)
SARVAM_API_KEY (Secret)
SARVAM_SPEAKER (Optional Secret, defaults to shubh_enhi_ads)
SARVAM_LANG (Optional Variable, defaults to en-IN)
Trigger the workflow manually from the Actions tab to generate your first test video.
