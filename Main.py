import os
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

# 3. किट के फोल्डर में स्क्रिप्ट और कैप्शन सेव करें
os.makedirs("projects/daily", exist_ok=True)
with open("projects/daily/voice.txt", "w", encoding="utf-8") as f:
    f.write(script_text)
with open("projects/daily/captions.txt", "w", encoding="utf-8") as f:
    f.write(script_text)

# 4. 100% फ्री AI वॉइस (Edge-TTS) बनाएं
os.makedirs("public/reels/daily", exist_ok=True)
async def make_voice():
    comm = edge_tts.Communicate(script_text, "hi-IN-MadhurNeural", rate="+12%")
    await comm.save("public/reels/daily/vo.mp3")

asyncio.run(make_voice())
subprocess.run(["ffmpeg", "-y", "-i", "public/reels/daily/vo.mp3", "public/reels/daily/vo.wav"], check=True)

# 5. किट के लिप-सिंक, कैप्शन और Remotion रेंडर को चलाएं
subprocess.run(["python3", "tools/captions/words.py", "public/reels/daily/vo.wav", "projects/daily/captions.txt", "public/reels/daily/captions.words.json"], check=True)
subprocess.run(["node", "tools/lipsync.mjs", "daily"], check=True)
subprocess.run(["node", "tools/render.mjs", "daily"], check=True)

video_path = "out/daily.mp4" if os.path.exists("out/daily.mp4") else "out/Demo.mp4"

# 6. पब्लिक लिंक बनाएं और Telegram व Zapier पर भेजें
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
