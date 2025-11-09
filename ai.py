# Gemini-based question generation and response summarization
from typing import Optional
import google.generativeai as genai
from PIL import Image
from .config import GEMINI_API_KEY

# Configure Gemini
if GEMINI_API_KEY:
    genai.configure(api_key=GEMINI_API_KEY)
else:
    print("[ai] Warning: GEMINI_API_KEY not set. AI features disabled.")

def _get_model():
    # Favor fast model for low latency demos
    return genai.GenerativeModel("gemini-1.5-flash")

def describe_scene_and_ask_question(image_path: Optional[str]) -> str:
    if not GEMINI_API_KEY:
        return "I don't have an API key configured."
    model = _get_model()
    prompt = "Describe this scene in one sentence and then craft ONE short, friendly interview question."
    if image_path:
        img = Image.open(image_path)
        resp = model.generate_content([prompt, img])
    else:
        resp = model.generate_content(prompt)
    return (resp.text or "").strip()

def followup_question_from_answer(answer_text: str) -> str:
    if not GEMINI_API_KEY:
        return "I couldn't process the response."
    model = _get_model()
    prompt = f"The interviewee said: '{answer_text}'. Ask ONE short, natural follow-up question."
    resp = model.generate_content(prompt)
    return (resp.text or "").strip()

def summarize_answer(answer_text: str) -> str:
    if not GEMINI_API_KEY:
        return "No summary (no API key)."
    model = _get_model()
    prompt = f"Summarize the following reply in one sentence: {answer_text}"
    resp = model.generate_content(prompt)
    return (resp.text or "").strip()
