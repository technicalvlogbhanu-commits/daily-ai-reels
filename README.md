# daily-ai-reels import os
import asyncio
import subprocess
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

# 2. Hugging Face (100% फ्री) से रोज़ नई स्क्रिप्ट तैयार करें
prompt = f"""तुम एक प्रोफेशनल ऐप डेवलपर, वेबसाइट डेवलपर और वीडियो एडिटर हो।
आज तुम्हारी डेली चैलेंज सीरीज़ का 'Day {day}' है।
एक छोटी, दमदार और तेज़ रफ़्तार Instagram Reel की हिंदी स्क्रिप्ट लिखो (लगभग 35-45 शब्द), जिसमें:
1. शुरुआत एक जबरदस्त हुक से हो: "Day {day} — आज..."
2. हर दिन अलग काम बताओ: जैसे किसी क्लाइंट का नया ऐप या वेबसाइट बनाया, या किसी क्रिएटर का वीडियो एडिट किया, या खुद एक नया प्रोजेक्ट तैयार किया।
3. बिल्कुल आखिर में यह सटीक लाइन ज़रूर जोड़ो:
"अगर आपको किसी भी तरह की वेबसाइट या ऐप बनवानी है, या वीडियो एडिट करवानी है, तो संपर्क करें—अगर 3000 रुपये दोगे तो ऐप को Google Play Store पर भी पब्लिश कर दूँगा। डायरेक्ट लिंक स्टोरी में जाकर चेक करें।"

सिर्फ बोलने वाली स्क्रिप्ट लिखो, कोई हेडिंग या इमोजी मत डालो।"""

hf_response = requests.post(
    "https://huggingface.co",
    headers={"Authorization": f"Bearer {HF_TOKEN}", "Content-Type": "application/json"},
    json={
        "model": "Qwen/Qwen2.5-72B-Instruct",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 300
    }
).json()

script_text = hf_response["choices"][0]["message"]["content"].strip()

# 3. 100% फ्री AI वॉइस (Edge-TTS) बनाएं
os.makedirs("public", exist_ok=True)
async def make_voice():
    comm = edge_tts.Communicate(script_text, "hi-IN-MadhurNeural", rate="+12%")
    await comm.save("public/vo.mp3")

asyncio.run(make_voice())
subprocess.run(["ffmpeg", "-y", "-i", "public/vo.mp3", "public/vo.wav"], check=True)

# 4. Remotion से वीडियो रेंडर करें (अगर डेमो या कस्टम स्क्रिप्ट मौजूद है)
if os.path.exists("tools/render.mjs"):
    subprocess.run(["node", "tools/render.mjs"], check=False)
elif os.path.exists("package.json"):
    subprocess.run(["npx", "remotion", "render", "out/Demo.mp4"], check=False)

# अगर Remotion से वीडियो न बने, तो बैकअप के तौर पर ffmpeg से साफ़ वीडियो तैयार करें
video_path = "out/Demo.mp4" if os.path.exists("out/Demo.mp4") else "out/daily.mp4"
if not os.path.exists(video_path):
    os.makedirs("out", exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-f", "lavfi", "-i", "color=c=0x0f172a:s=1080x1920:r=30",
        "-i", "public/vo.mp3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", video_path
    ], check=True)

# 5. पब्लिक लिंक बनाएं और Telegram व Zapier पर भेजें
res = requests.post("https://tmpfiles.org", files={"file": open(video_path, "rb")}).json()
public_url = res["data"]["url"].replace("tmpfiles.org/", "tmpfiles.org/dl/")

caption = f"🔥 Day {day} | वेबसाइट, ऐप और वीडियो एडिटिंग के लिए संपर्क करें (Play Store पब्लिश सिर्फ ₹3,000 में) — डायरेक्ट लिंक स्टोरी/हाइलाइट में है!\n\n#appdeveloper #websitedesign #videoeditor #freelancer #day{day}"

requests.post(
    f"https://telegram.org{TELEGRAM_TOKEN}/sendVideo",
    data={"chat_id": CHAT_ID, "caption": f"{caption}\n\n🔗 Video Link: {public_url}"},
    files={"video": open(video_path, "rb")}
)

if ZAPIER_WEBHOOK:
    requests.post(ZAPIER_WEBHOOK, json={"video_url": public_url, "caption": caption, "day": day})
    
