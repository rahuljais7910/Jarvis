import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from google import genai

app = FastAPI(title="Mini Jarvis")

class ChatRequest(BaseModel):
    message: str

HTML_PAGE = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Mini Jarvis</title>
<style>
  body { font-family: sans-serif; background: #0f172a; color: #f8fafc; margin: 0; display: flex; flex-direction: column; height: 100vh; }
  header { background: #1e293b; padding: 14px 16px; display: flex; justify-content: space-between; align-items: center; font-weight: bold; font-size: 18px; border-bottom: 1px solid #334155; }
  #voiceToggle { background: #334155; color: #f8fafc; border: none; padding: 6px 12px; border-radius: 14px; font-size: 13px; cursor: pointer; }
  #chat { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 10px; }
  .msg { max-width: 80%; padding: 10px 14px; border-radius: 14px; line-height: 1.4; white-space: pre-wrap; }
  .user { background: #2563eb; align-self: flex-end; border-bottom-right-radius: 4px; }
  .bot { background: #1e293b; align-self: flex-start; border-bottom-left-radius: 4px; border: 1px solid #334155; }
  form { display: flex; padding: 10px; background: #1e293b; gap: 8px; border-top: 1px solid #334155; }
  input { flex: 1; padding: 12px; border-radius: 20px; border: none; outline: none; background: #0f172a; color: white; font-size: 15px; }
  button.action { padding: 0 15px; border-radius: 20px; border: none; background: #2563eb; color: white; font-weight: bold; cursor: pointer; font-size: 15px; }
  #micBtn { background: #059669; }
  #micBtn.listening { background: #dc2626; }
</style>
</head>
<body>
<header>
  <span>🤖 Mini Jarvis</span>
  <button id="voiceToggle" type="button">🔊 Awaz: ON</button>
</header>
<div id="chat">
  <div class="msg bot">Namaste! Main Mini Jarvis hoon. Mic dabakar boliye ya type kijiye.</div>
</div>
<form id="form">
  <button id="micBtn" class="action" type="button" title="Boliye">🎤</button>
  <input id="input" placeholder="Boliye ya likhiye..." autocomplete="off" required />
  <button class="action" type="submit">Bhejein</button>
</form>

<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const input = document.getElementById('input');
const micBtn = document.getElementById('micBtn');
const voiceToggle = document.getElementById('voiceToggle');

let speakEnabled = true;

voiceToggle.onclick = () => {
  speakEnabled = !speakEnabled;
  voiceToggle.textContent = speakEnabled ? '🔊 Awaz: ON' : '🔇 Awaz: OFF';
  if (!speakEnabled && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
};

function speakText(text) {
  if (!speakEnabled || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const cleanText = text.replace(/[*#_`]/g, '');
  const utter = new SpeechSynthesisUtterance(cleanText);
  utter.lang = 'hi-IN';
  utter.rate = 1.0;
  window.speechSynthesis.speak(utter);
}

function addMsg(text, cls) {
  const div = document.createElement('div');
  div.className = 'msg ' + cls;
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

async function sendMessage(text) {
  if (!text) return;
  addMsg(text, 'user');
  input.value = '';
  const loading = addMsg('Soch raha hoon...', 'bot');
  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text })
    });
    const data = await res.json();
    const reply = data.reply || data.error || 'Koi jawab nahi mila.';
    loading.textContent = reply;
    speakText(reply);
  } catch (err) {
    loading.textContent = 'Connection error: Server jaag raha hai, 10 second baad phir try karein.';
  }
}

form.onsubmit = (e) => {
  e.preventDefault();
  sendMessage(input.value.trim());
};

// Speech Recognition (Mic)
const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
if (SpeechRecognition) {
  const recognition = new SpeechRecognition();
  recognition.lang = 'hi-IN';
  recognition.interimResults = false;

  micBtn.onclick = () => {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
    try {
      recognition.start();
      micBtn.classList.add('listening');
      micBtn.textContent = '🛑';
    } catch (e) {}
  };

  recognition.onresult = (event) => {
    const transcript = event.results[0][0].transcript;
    sendMessage(transcript);
  };

  recognition.onend = () => {
    micBtn.classList.remove('listening');
    micBtn.textContent = '🎤';
  };

  recognition.onerror = () => {
    micBtn.classList.remove('listening');
    micBtn.textContent = '🎤';
  };
} else {
  micBtn.style.display = 'none';
}
</script>
</body>
</html>
"""

@app.get("/", response_class=HTMLResponse)
def home():
    return HTML_PAGE

@app.post("/chat")
def chat(req: ChatRequest):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return {"error": "GEMINI_API_KEY set nahi hai. Pehle environment variable set karo."}
    client = genai.Client(api_key=api_key)
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents="Tum Mini Jarvis ho. Jawab chhota, natural aur bolne layak rakho (zyada lambe paragraph ya symbols mat lagana). User ka sawal: " + req.message,
    )
    return {"reply": response.text}