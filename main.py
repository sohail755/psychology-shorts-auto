import asyncio
import os
import random
import requests
import edge_tts
from google import genai
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips

# 1. API Keys read karein
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
PIXABAY_API_KEY = os.environ.get("PIXABAY_API_KEY")

# 2. Gemini se Hindi Psychology Fact script likhwana
def generate_script():
    client = genai.Client(api_key=GEMINI_API_KEY)
    prompt = (
        "Ek engaging aur viral 30-second YouTube Shorts script likho Hindi (Devanagari) me "
        "jo Psychology ya Human Behavior Fact par ho. "
        "Shuruaat ek shocking hook line se karo. "
        "Sirf bolne wala voiceover text do — koi title, hashtag, emoji, ya stage directions mat likho."
    )
    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )
    text = response.text.strip()
    print("Generated Script:\n", text)
    return text

# 3. Free Hindi AI Voiceover banana (Edge-TTS)
async def create_voiceover(text, output_path="voice.mp3"):
    communicate = edge_tts.Communicate(text, "hi-IN-MadhurNeural", rate="+5%")
    await communicate.save(output_path)

# 4. Pixabay se vertical HD video clip download karna
def download_background_video(output_path="bg.mp4"):
    keywords = ["mind", "brain", "thinking", "dark aesthetic", "city night", "abstract dark", "loneliness"]
    query = random.choice(keywords)
    url = f"https://pixabay.com/api/videos/?key={PIXABAY_API_KEY}&q={query}&per_page=10"
    r = requests.get(url)
    data = r.json()

    if not data.get("hits"):
        url = f"https://pixabay.com/api/videos/?key={PIXABAY_API_KEY}&q=nature+dark&per_page=10"
        data = requests.get(url).json()

    hit = random.choice(data["hits"])
    video_url = hit["videos"]["medium"]["url"]
    print(f"Downloading video clip ({query}): {video_url}")

    video_data = requests.get(video_url).content
    with open(output_path, "wb") as f:
        f.write(video_data)

# 5. Audio + Video jodkar 9:16 YouTube Short banana
def create_short_video(audio_path="voice.mp3", bg_path="bg.mp4", output_path="final_short.mp4"):
    audio = AudioFileClip(audio_path)
    bg = VideoFileClip(bg_path).without_audio()

    # Video ko 9:16 (Vertical Shorts) crop karein
    w, h = bg.size
    target_w = int(h * 9 / 16)
    if target_w < w:
        x_center = w / 2
        bg = bg.crop(x1=x_center - target_w / 2, y1=0, x2=x_center + target_w / 2, y2=h)
    bg = bg.resize((720, 1280))

    # Agar video clip audio se chhoti ho to loop karein
    if bg.duration < audio.duration:
        loops = int(audio.duration // bg.duration) + 1
        bg = concatenate_videoclips([bg] * loops)

    final_video = bg.subclip(0, audio.duration).set_audio(audio)
    final_video.write_videofile(output_path, fps=24, codec="libx264", audio_codec="aac")
    audio.close()
    bg.close()
    final_video.close()
    print("Video successfully ban gaya:", output_path)

if __name__ == "__main__":
    script = generate_script()
    with open("script.txt", "w", encoding="utf-8") as f:
        f.write(script)
    asyncio.run(create_voiceover(script))
    download_background_video()
    create_short_video()
