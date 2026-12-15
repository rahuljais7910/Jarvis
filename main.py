import os
from fastapi import FastAPI
from pydantic import BaseModel
from google import genai

app = FastAPI(title="Mini Jarvis")


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def home():
    return {"status": "Mini Jarvis is running"}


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