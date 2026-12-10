import os
import base64
import cv2
import ollama
import easyocr
from dotenv import load_dotenv

load_dotenv()

_ocr_reader = None

def _get_ocr():
    global _ocr_reader
    if _ocr_reader is None:
        _ocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    return _ocr_reader

def _frame_to_b64(frame_path: str) -> str:
    with open(frame_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")

def _is_text_heavy(frame_path: str) -> bool:
    img = cv2.imread(frame_path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        return False
    _, thresh = cv2.threshold(img, 180, 255, cv2.THRESH_BINARY)
    white_ratio = cv2.countNonZero(thresh) / thresh.size
    return white_ratio > 0.55

def summarize_keyframe(frame_path: str, transcript_snippet: str) -> str:
    use_vision = os.getenv("USE_VISION_MODEL", "1") == "1"
    vision_model = os.getenv("VISION_MODEL", "llama3.2-vision")

    if use_vision:
        try:
            b64 = _frame_to_b64(frame_path)
            prompt = (
                f'The speaker says: "{transcript_snippet}". '
                "Summarize the visual change and speech context in under 15 words."
            )
            response = ollama.chat(
                model=vision_model,
                messages=[{
                    "role": "user",
                    "content": prompt,
                    "images": [b64]
                }]
            )
            return response["message"]["content"].strip()
        except Exception:
            pass

    if _is_text_heavy(frame_path):
        try:
            reader = _get_ocr()
            results = reader.readtext(frame_path, detail=0)
            ocr_text = " ".join(results[:12]).strip()
            if ocr_text:
                words = transcript_snippet.split()[:10]
                return f"[Slide: {ocr_text[:60]}] {' '.join(words)}..."
        except Exception:
            pass

    words = transcript_snippet.split()
    return " ".join(words[:20]) + ("..." if len(words) > 20 else "")

def get_context_window(transcript: list[dict], timestamp: float, window: float = 10.0) -> str:
    relevant = [
        seg["text"] for seg in transcript
        if seg["start"] >= timestamp - window and seg["end"] <= timestamp + window
    ]
    return " ".join(relevant).strip()
