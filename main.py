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
  header { background: #1e293b; padding: 14px; text-align: center; font-weight: bold; font-size: 18px; border-bottom: 1px solid #334155; }
  #chat { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 10px; }
  .msg { max-width: 80%; padding: 10px 14px; border-radius: 14px; line-height: 1.4; white-space: pre-wrap; }
  .user { background: #2563eb; align-self: flex-end; border-bottom-right-radius: 4px; }
  .bot { background: #1e293b; align-self: flex-start; border-bottom-left-radius: 4px; border: 1px solid #334155; }
  form { display: flex; padding: 10px; background: #1e293b; gap: 8px; border-top: 1px solid #334155; }
  input { flex: 1; padding: 12px; border-radius: 20px; border: none; outline: none; background: #0f172a; color: white; font-size: 15px; }
  button { padding: 0 18px; border-radius: 20px; border: none; background: #2563eb; color: white; font-weight: bold; cursor: pointer; }
</style>
</head>
<body>
<header>🤖 Mini Jarvis</header>
<div id="chat">
  <div class="msg bot">नमस्ते! मैं Mini Jarvis हूँ। बताइए, क्या मदद करूँ?</div>
</div>
<form id="form">
  <input id="input" placeholder="यहाँ मैसेज लिखें..." autocomplete="off" required />
  <button type="submit">भेजें</button>
</form>
<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const input = document.getElementById('input');

function addMsg(text, cls) {
  const div = document.createElement('div');
  div.className = 'msg ' + cls;
  div.textContent = text;
  chat.appendChild(div);
  chat.scrollTop = chat.scrollHeight;
  return div;
}

form.onsubmit = async (e) => {
  e.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  addMsg(text, 'user');
  input.value = '';
  const loading = addMsg('सोच रहा हूँ...', 'bot');
  try {
    const res = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text })
    });
    const data = await res.json();
    loading.textContent = data.reply || data.error || 'कोई जवाब नहीं मिला।';
  } catch (err) {
    loading.textContent = 'कनेक्शन एरर: सर्वर जाग रहा है, कृपया 10 सेकंड बाद फिर कोशिश करें।';
  }
};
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
        contents=req.message,
    )
    return {"reply": response.text}