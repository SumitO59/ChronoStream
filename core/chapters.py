import json
import os
import numpy as np
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

load_dotenv()

_model = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model

def _cosine(a, b):
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    if denom == 0:
        return 1.0
    return float(np.dot(a, b) / denom)

def generate_chapters(transcript: list[dict]) -> list[dict]:
    os.makedirs("data", exist_ok=True)

    if not transcript:
        with open("data/chapters.json", "w") as f:
            json.dump([], f)
        return []

    if len(transcript) == 1:
        seg = transcript[0]
        chapters = [{
            "title": " ".join(seg["text"].split()[:6]).capitalize() + ("..." if len(seg["text"].split()) > 6 else ""),
            "timestamp": seg["start"],
            "timestamp_str": f"{int(seg['start'] // 60):02d}:{int(seg['start'] % 60):02d}",
            "segment_count": 1,
        }]
        with open("data/chapters.json", "w") as f:
            json.dump(chapters, f, indent=2)
        return chapters

    model = _get_model()
    texts = [seg["text"] for seg in transcript]
    embeddings = model.encode(texts, show_progress_bar=False)

    # Target chapter count
    max_chapters = int(os.getenv("CHAPTER_COUNT", min(10, max(2, len(transcript) // 8))))

    # Sliding window: compare each segment's embedding to a rolling context window
    # of the preceding N segments. A sharp cosine drop = topic shift.
    window = max(2, len(transcript) // 20)
    scores = []
    for i in range(len(transcript)):
        if i < window:
            scores.append(1.0)
            continue
        ctx = np.mean(embeddings[max(0, i - window):i], axis=0)
        scores.append(_cosine(embeddings[i], ctx))

    # Find the sharpest drops as boundary candidates
    drop_indices = sorted(range(len(scores)), key=lambda i: scores[i])

    # Keep only boundaries with minimum gap between them (avoid clustering at one spot)
    min_gap = max(2, len(transcript) // (max_chapters + 1))
    boundaries = [0]
    for idx in drop_indices:
        if idx == 0:
            continue
        if all(abs(idx - b) >= min_gap for b in boundaries):
            boundaries.append(idx)
        if len(boundaries) >= max_chapters:
            break

    boundaries = sorted(boundaries)

    # Build chapters from boundaries
    chapters = []
    for b_idx, start_i in enumerate(boundaries):
        end_i = boundaries[b_idx + 1] if b_idx + 1 < len(boundaries) else len(transcript)
        seg_slice = transcript[start_i:end_i]

        combined = " ".join(s["text"] for s in seg_slice)
        words = combined.split()
        title = " ".join(words[:6]).capitalize()
        if len(words) > 6:
            title += "..."

        ts = transcript[start_i]["start"]
        chapters.append({
            "title": title,
            "timestamp": ts,
            "timestamp_str": f"{int(ts // 60):02d}:{int(ts % 60):02d}",
            "segment_count": len(seg_slice),
        })

    with open("data/chapters.json", "w") as f:
        json.dump(chapters, f, indent=2)

    return chapters
