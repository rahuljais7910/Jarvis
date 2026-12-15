import os
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel
from google import genai

app = FastAPI(title="Mini Jarvis")

class ChatRequest(BaseModel):
    message: str

MANIFEST_DATA = {
    "name": "Mini Jarvis",
    "short_name": "Mini Jarvis",
    "start_url": "/",
    "display": "standalone",
    "background_color": "#0f172a",
    "theme_color": "#0f172a",
    "orientation": "portrait",
    "icons": [
        {
            "src": "https://cdn-icons-png.flaticon.com/512/4712/4712109.png",
            "sizes": "512x512",
            "type": "image/png"
        }
    ]
}

SW_JS = """
self.addEventListener('install', (event) => {
  self.skipWaiting();
});

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener('fetch', (event) => {
  event.respondWith(fetch(event.request));
});
"""

HTML_PAGE = """
<!DOCTYPE html>
<html lang="hi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="theme-color" content="#0f172a">
<link rel="manifest" href="/manifest.json">
<title>Mini Jarvis</title>
<style>
  body { font-family: sans-serif; background: #0f172a; color: #f8fafc; margin: 0; display: flex; flex-direction: column; height: 100vh; }
  header { background: #1e293b; padding: 12px 14px; display: flex; justify-content: space-between; align-items: center; font-weight: bold; font-size: 17px; border-bottom: 1px solid #334155; }
  .header-btns { display: flex; gap: 8px; }
  .top-btn { background: #334155; color: #f8fafc; border: none; padding: 6px 11px; border-radius: 14px; font-size: 13px; cursor: pointer; }
  #voicePanel { display: none; background: #172033; padding: 12px 14px; border-bottom: 1px solid #334155; font-size: 13px; }
  #voicePanel.open { display: block; }
  .ctrl-row { margin-bottom: 10px; }
  .ctrl-row label { display: block; margin-bottom: 4px; color: #cbd5e1; }
  select, input[type="range"] { width: 100%; }
  select { padding: 7px; border-radius: 8px; background: #0f172a; color: #f8fafc; border: 1px solid #475569; }
  #testVoiceBtn { background: #0284c7; color: #fff; border: none; padding: 7px 12px; border-radius: 8px; cursor: pointer; font-weight: bold; }
  #chat { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 10px; }
  .msg { max-width: 80%; padding: 10px 14px; border-radius: 14px; line-height: 1.4; white-space: pre-wrap; }
  .user { background: #2563eb; align-self: flex-end; border-bottom-right-radius: 4px; }
  .bot { background: #1e293b; align-self: flex-start; border-bottom-left-radius: 4px; border: 1px solid #334155; }
  form { display: flex; padding: 10px; background: #1e293b; gap: 8px; border-top: 1px solid #334155; }
  input[type="text"] { flex: 1; padding: 12px; border-radius: 20px; border: none; outline: none; background: #0f172a; color: white; font-size: 15px; }
  button.action { padding: 0 15px; border-radius: 20px; border: none; background: #2563eb; color: white; font-weight: bold; cursor: pointer; font-size: 15px; }
  #micBtn { background: #059669; }
  #micBtn.listening { background: #dc2626; }
</style>
</head>
<body>
<header>
  <span>🤖 Mini Jarvis</span>
  <div class="header-btns">
    <button id="settingsBtn" class="top-btn" type="button">⚙️ Awaz Set</button>
    <button id="voiceToggle" class="top-btn" type="button">🔊 ON</button>
  </div>
</header>

<div id="voicePanel">
  <div class="ctrl-row">
    <label for="voiceSelect">Awaz chunein:</label>
    <select id="voiceSelect"></select>
  </div>
  <div class="ctrl-row">
    <label for="pitchRange">Pitch (Bhaari / Patli): <span id="pitchVal">1.0</span></label>
    <input id="pitchRange" type="range" min="0.6" max="1.6" step="0.05" value="1.0" />
  </div>
  <div class="ctrl-row">
    <label for="rateRange">Speed (Gati): <span id="rateVal">1.0</span></label>
    <input id="rateRange" type="range" min="0.7" max="1.4" step="0.05" value="1.0" />
  </div>
  <button id="testVoiceBtn" type="button">▶ Awaz Check Karein</button>
</div>

<div id="chat">
  <div class="msg bot">Namaste! Main Mini Jarvis hoon. Upar "Awaz Set" se apni pasand ki awaz chuniye ya mic dabakar boliye.</div>
</div>

<form id="form">
  <button id="micBtn" class="action" type="button" title="Boliye">🎤</button>
  <input id="input" type="text" placeholder="Boliye ya likhiye..." autocomplete="off" required />
  <button class="action" type="submit">Bhejein</button>
</form>

<script>
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/sw.js').catch(() => {});
  });
}

const chat = document.getElementById('chat');
const form = document.getElementById('form');
const input = document.getElementById('input');
const micBtn = document.getElementById('micBtn');
const voiceToggle = document.getElementById('voiceToggle');
const settingsBtn = document.getElementById('settingsBtn');
const voicePanel = document.getElementById('voicePanel');
const voiceSelect = document.getElementById('voiceSelect');
const pitchRange = document.getElementById('pitchRange');
const rateRange = document.getElementById('rateRange');
const pitchVal = document.getElementById('pitchVal');
const rateVal = document.getElementById('rateVal');
const testVoiceBtn = document.getElementById('testVoiceBtn');

let speakEnabled = localStorage.getItem('jarvis_speak') !== 'off';
let voices = [];

function updateToggleUI() {
  voiceToggle.textContent = speakEnabled ? '🔊 ON' : '🔇 OFF';
}
updateToggleUI();

voiceToggle.onclick = () => {
  speakEnabled = !speakEnabled;
  localStorage.setItem('jarvis_speak', speakEnabled ? 'on' : 'off');
  updateToggleUI();
  if (!speakEnabled && 'speechSynthesis' in window) {
    window.speechSynthesis.cancel();
  }
};

settingsBtn.onclick = () => {
  voicePanel.classList.toggle('open');
  populateVoices();
};

function populateVoices() {
  if (!('speechSynthesis' in window)) return;
  voices = window.speechSynthesis.getVoices();
  const savedVoice = localStorage.getItem('jarvis_voice');
  voiceSelect.innerHTML = '';

  voices.forEach((v) => {
    const opt = document.createElement('option');
    opt.value = v.name;
    opt.textContent = `${v.name} (${v.lang})`;
    if (savedVoice && v.name === savedVoice) {
      opt.selected = true;
    }
    voiceSelect.appendChild(opt);
  });

  if (!savedVoice && voices.length > 0) {
    const hindiVoice = voices.find(v => v.lang && v.lang.toLowerCase().startsWith('hi'));
    if (hindiVoice) voiceSelect.value = hindiVoice.name;
  }
}

if ('speechSynthesis' in window) {
  populateVoices();
  window.speechSynthesis.onvoiceschanged = populateVoices;
}

const savedPitch = localStorage.getItem('jarvis_pitch');
const savedRate = localStorage.getItem('jarvis_rate');
if (savedPitch) { pitchRange.value = savedPitch; pitchVal.textContent = savedPitch; }
if (savedRate) { rateRange.value = savedRate; rateVal.textContent = savedRate; }

voiceSelect.onchange = () => {
  localStorage.setItem('jarvis_voice', voiceSelect.value);
};

pitchRange.oninput = () => {
  pitchVal.textContent = pitchRange.value;
  localStorage.setItem('jarvis_pitch', pitchRange.value);
};

rateRange.oninput = () => {
  rateVal.textContent = rateRange.value;
  localStorage.setItem('jarvis_rate', rateRange.value);
};

function speakText(text, force = false) {
  if ((!speakEnabled && !force) || !('speechSynthesis' in window)) return;
  window.speechSynthesis.cancel();
  const cleanText = text.replace(/[*#_`]/g, '');
  const utter = new SpeechSynthesisUtterance(cleanText);

  const selected = voices.find(v => v.name === voiceSelect.value);
  if (selected) {
    utter.voice = selected;
    utter.lang = selected.lang;
  } else {
    utter.lang = 'hi-IN';
  }
  utter.pitch = parseFloat(pitchRange.value) || 1.0;
  utter.rate = parseFloat(rateRange.value) || 1.0;
  window.speechSynthesis.speak(utter);
}

testVoiceBtn.onclick = () => {
  speakText('Hello! Main Mini Jarvis hoon, kya yeh awaz aapko pasand aayi?', true);
};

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

@app.get("/manifest.json")
def manifest():
    return JSONResponse(MANIFEST_DATA, media_type="application/manifest+json")

@app.get("/sw.js")
def service_worker():
    return Response(SW_JS, media_type="application/javascript")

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