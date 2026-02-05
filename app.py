from flask import Flask, request, render_template_string
from gtts import gTTS
from langdetect import detect
import datetime, os, webbrowser, requests

# ================= CONFIG =================
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"

app = Flask(__name__)

# 👉 MEMORY (last 6 messages)
conversation_memory = []

# ================= VOICE =================
def speak(text):
    try:
        try:
            lang = detect(text)
            if lang not in ["hi", "en"]:
                lang = "en"
        except:
            lang = "en"

        path = "/sdcard/jarvis_reply.mp3"
        gTTS(text=text, lang=lang).save(path)

        os.system(
            "am start -a android.intent.action.VIEW "
            f"-d file://{path} -t audio/mpeg"
        )
    except:
        pass

# ================= CLEAN TEXT =================
def clean_text(text):
    return text.replace("*", "").replace("\n", " ").strip()

# ================= BASIC COMMANDS =================
def basic_commands(cmd):
    c = cmd.lower()

    if "time" in c:
        return datetime.datetime.now().strftime("Abhi time %I:%M %p hai")

    if "date" in c:
        return datetime.datetime.now().strftime("Aaj date %d %B %Y hai")

    if "open google" in c:
        webbrowser.open("https://google.com")
        return "Google open kar diya"

    if "open youtube" in c:
        webbrowser.open("https://youtube.com")
        return "YouTube open kar diya"

    if c.startswith("open "):
        site = c.replace("open ", "").strip()
        if not site.startswith("http"):
            site = "https://" + site
        webbrowser.open(site)
        return f"{site} open kar diya"

    return None

# ================= AI WITH MEMORY =================
def ai_reply(user_msg):
    global conversation_memory

    try:
        # add user message to memory
        conversation_memory.append({"role": "user", "content": user_msg})
        conversation_memory = conversation_memory[-6:]  # limit memory

        messages = [
            {
                "role": "system",
                "content": (
                    "You are Jarvis, a friendly AI assistant. "
                    "Talk like a normal human in Hinglish. "
                    "Remember previous messages and respond naturally."
                )
            }
        ] + conversation_memory

        payload = {
            "model": "llama3-8b-8192",
            "messages": messages,
            "temperature": 0.7
        }

        headers = {
            "Authorization": f"Bearer {GROQ_API_KEY}",
            "Content-Type": "application/json"
        }

        r = requests.post(GROQ_URL, headers=headers, json=payload, timeout=30)

        if r.status_code != 200:
            return "AI thoda busy lag raha hai bhai 😅"

        data = r.json()
        reply = data["choices"][0]["message"]["content"]
        reply = clean_text(reply)

        # add assistant reply to memory
        conversation_memory.append({"role": "assistant", "content": reply})
        conversation_memory = conversation_memory[-6:]

        return reply

    except Exception as e:
        print("AI ERROR:", e)
        return "AI error aa gaya"

# ================= UI =================
HTML = """
<!DOCTYPE html>
<html>
<head>
<title>Jarvis AI</title>
<style>
body {
  background:#020617;color:white;font-family:Arial;
  display:flex;justify-content:center;align-items:center;height:100vh;
}
.box {
  background:#0f172a;padding:25px;border-radius:12px;width:360px;text-align:center;
}
input {
  width:100%;padding:10px;border-radius:6px;border:none;margin-bottom:12px;
}
button {
  width:100%;padding:10px;border:none;border-radius:6px;
  background:#22c55e;font-size:16px;
}
.reply {margin-top:15px;color:#38bdf8;}
</style>
</head>
<body>
<div class="box">
<h2>🤖 Jarvis</h2>
<form method="POST">
<input name="command" placeholder="Type your message..." required>
<button>Send</button>
</form>
{% if reply %}
<div class="reply">Jarvis: {{ reply }}</div>
{% endif %}
</div>
</body>
</html>
"""

# ================= MAIN =================
@app.route("/", methods=["GET", "POST"])
def home():
    reply = ""

    if request.method == "POST":
        command = request.form["command"]

        basic = basic_commands(command)
        if basic:
            reply = basic
        else:
            reply = ai_reply(command)

        speak(reply)

    return render_template_string(HTML, reply=reply)

# ================= START =================
if __name__ == "__main__":
    print("🔥 Jarvis AI with MEMORY running")
    app.run(host="0.0.0.0", port=5000, debug=True)
