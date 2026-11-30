import os
import time
import requests
from gtts import gTTS
from moviepy.editor import ImageClip, AudioFileClip, concatenate_videoclips

# 1. आपकी मौजूदा Hugging Face API Key (GitHub Secrets से अपने आप ले लेगा)
HF_TOKEN = os.environ.get("HF_TOKEN")
HEADERS = {
    "Authorization": f"Bearer {HF_TOKEN}",
    "Content-Type": "application/json"
}

# 2. रील की कहानी (Script) लिखने का फंक्शन (नया सर्वर + ऑटो बैकअप)
def get_reel_script():
    url = "https://huggingface.co"
    payload = {
        "model": "Qwen/Qwen2.5-7B-Instruct",
        "messages": [
            {
                "role": "user",
                "content": "Write a short, engaging 30-second motivational or interesting fact script in Hindi for an Instagram Reel. Give only the spoken lines in 3 short sentences."
            }
        ],
        "max_tokens": 250
    }
    response = requests.post(url, headers=HEADERS, json=payload)
    if response.status_code == 200:
        return response.json()["choices"]["message"]["content"].strip()
    else:
        raise Exception(f"Script Error ({response.status_code}): {response.text}")

# 3. रील के लिए फोटो (Images) बनाने का फंक्शन (नया सर्वर + ऑटो बैकअप)
def generate_image(prompt, filename):
    models = [
        "https://huggingface.co",
        "https://huggingface.co"
    ]
    img_headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    
    for model_url in models:
        for attempt in range(3):
            res = requests.post(model_url, headers=img_headers, json={"inputs": prompt})
            if res.status_code == 200:
                with open(filename, "wb") as f:
                    f.write(res.content)
                return
            elif res.status_code == 503:
                time.sleep(10)
            else:
                break
    raise Exception("Image generation failed on all models!")

# 4. मुख्य प्रोग्राम (सब कुछ एक साथ जोड़कर रील बनाएगा)
def create_reel():
    print("1. स्क्रिप्ट लिख रहे हैं...")
    script = get_reel_script()
    print("स्क्रिप्ट:", script)

    print("2. आवाज (Voiceover) बना रहे हैं...")
    tts = gTTS(text=script, lang="hi", slow=False)
    tts.save("voice.mp3")
    audio = AudioFileClip("voice.mp3")
    total_duration = audio.duration

    print("3. रील के लिए 3 AI फोटो बना रहे हैं...")
    prompts = [
        "cinematic vertical wallpaper, inspiring sunrise over mountains, 8k, realistic",
        "cinematic vertical art, glowing futuristic brain ideas, dark background, 8k",
        "cinematic vertical photo, person standing on top of cliff looking at stars, 8k"
    ]
    
    clips = []
    clip_duration = total_duration / len(prompts)

    for i, p in enumerate(prompts):
        img_name = f"img_{i}.png"
        generate_image(p, img_name)
        clip = ImageClip(img_name).set_duration(clip_duration).resize((1080, 1920))
        clips.append(clip)

    print("4. फाइनल रील वीडियो तैयार कर रहे हैं...")
    final_video = concatenate_videoclips(clips, method="compose").set_audio(audio)
    final_video.write_videofile("final_reel.mp4", fps=24, codec="libx264", audio_codec="aac")
    print("रील बनकर तैयार है: final_reel.mp4")

if __name__ == "__main__":
    create_reel()
    import os
import asyncio
import subprocess
import textwrap
import edge_tts
import requests

HF_TOKEN = os.environ["HF_TOKEN"]
TELEGRAM_TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["CHAT_ID"]
ZAPIER_WEBHOOK = os.environ.get("ZAPIER_WEBHOOK", "")

# 1. दिन (Day X) गिनें और अगला दिन सेव करें
day_file = "day.txt"
day = int(open(day_file).read().strip()) if os.path.exists(day_file) else 1
with open(day_file, "w") as f:
    f.write(str(day + 1))

# 2. Hugging Face (100% फ्री) से रोज़ नई हिंदी स्क्रिप्ट तैयार करें
prompt = f"""तुम एक प्रोफेशनल ऐप डेवलपर, वेबसाइट डेवलपर और वीडियो एडिटर हो।
आज तुम्हारी डेली चैलेंज सीरीज़ का 'Day {day}' है।
एक छोटी, दमदार और तेज़ रफ़्तार Instagram Reel की हिंदी स्क्रिप्ट लिखो (लगभग 35-45 शब्द), जिसमें:
1. शुरुआत एक जबरदस्त हुक से हो: "Day {day} — आज..."
2. हर दिन अलग काम बताओ: जैसे किसी क्लाइंट का नया ऐप या वेबसाइट बनाया, या किसी क्रिएटर का वीडियो एडिट किया, या खुद एक नया प्रोजेक्ट तैयार किया।
3. बिल्कुल आखिर में यह सटीक लाइन ज़रूर जोड़ो:
"अगर आपको किसी भी तरह की वेबसाइट या ऐप बनवानी है, या वीडियो एडिट करवानी है, तो संपर्क करें—अगर 3000 रुपये दोगे तो ऐप को Google Play Store पर भी पब्लिश कर दूँगा। डायरेक्ट लिंक स्टोरी में जाकर चेक करें।"

सिर्फ बोलने वाली स्क्रिप्ट लिखो, कोई हेडिंग या इमोजी मत डालो।"""

res_hf = requests.post(
    "https://huggingface.co",
    headers={"Authorization": f"Bearer {HF_TOKEN}", "Content-Type": "application/json"},
    json={
        "model": "Qwen/Qwen2.5-72B-Instruct",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 300
    }
)

if res_hf.status_code != 200:
    raise Exception(f"Hugging Face Error ({res_hf.status_code}): {res_hf.text}")

script_text = res_hf.json()["choices"]["message"]["content"].strip()

# 3. 100% फ्री AI वॉइस (Edge-TTS) बनाएं
os.makedirs("out", exist_ok=True)
async def make_voice():
    comm = edge_tts.Communicate(script_text, "hi-IN-MadhurNeural", rate="+12%")
    await comm.save("out/vo.mp3")

asyncio.run(make_voice())

# 4. स्क्रीन पर लिखने के लिए टेक्स्ट तैयार करें और शानदार रील (1080x1920) रेंडर करें
wrapped_text = "\n".join(textwrap.wrap(script_text, width=28))
with open("out/reel_text.txt", "w", encoding="utf-8") as f:
    f.write(f"DAY {day} CHALLENGE\n\n{wrapped_text}")

video_path = "out/daily_reel.mp4"
subprocess.run([
    "ffmpeg", "-y",
    "-f", "lavfi", "-i", "color=c=0x0b1120:s=1080x1920:r=30",
    "-i", "out/vo.mp3",
    "-vf", "drawtext=fontfile=/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf:textfile=out/reel_text.txt:fontcolor=white:fontsize=46:line_spacing=18:x=(w-text_w)/2:y=(h-text_h)/2:box=1:boxcolor=black@0.5:boxborderw=30",
    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
    video_path
], check=True)

# 5. सुरक्षित पब्लिक लिंक बनाएं (catbox.moe या tmpfiles)
public_url = ""
try:
    res_up = requests.post("https://catbox.moe", data={"reqtype": "fileupload"}, files={"fileToUpload": open(video_path, "rb")}, timeout=30)
    if res_up.status_code == 200 and res_up.text.startswith("http"):
        public_url = res_up.text.strip()
except Exception:
    pass

caption = f"🔥 Day {day} | वेबसाइट, ऐप और वीडियो एडिटिंग के लिए संपर्क करें (Play Store पब्लिश सिर्फ ₹3,000 में) — डायरेक्ट लिंक स्टोरी/हाइलाइट में है!\n\n#appdeveloper #websitedesign #videoeditor #freelancer #day{day}"
full_caption = f"{caption}\n\n🔗 Video Link: {public_url}" if public_url else caption

# 6. सीधे Telegram पर वीडियो भेजें
tg_res = requests.post(
    f"https://telegram.org{TELEGRAM_TOKEN}/sendVideo",
    data={"chat_id": CHAT_ID, "caption": full_caption},
    files={"video": open(video_path, "rb")}
)
print("Telegram Status:", tg_res.status_code, tg_res.text)

if ZAPIER_WEBHOOK and public_url:
    requests.post(ZAPIER_WEBHOOK, json={"video_url": public_url, "caption": caption, "day": day})
