import os
import json
import chromadb
from sentence_transformers import SentenceTransformer
from core.summarizer import summarize_keyframe, get_context_window
from dotenv import load_dotenv

load_dotenv()

_model = None
_collection = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer("all-MiniLM-L6-v2")
    return _model

def _get_collection():
    global _collection
    if _collection is None:
        persist_dir = os.getenv("CHROMA_PERSIST_DIR", "./data/chroma")
        client = chromadb.PersistentClient(path=persist_dir)
        _collection = client.get_or_create_collection("chronostream")
    return _collection

def build_index(transcript: list[dict], visual_changes: list[dict]):
    collection = _get_collection()
    model = _get_model()

    keyframe_map = {c["timestamp"]: c for c in visual_changes}
    change_times = set(keyframe_map.keys())

    documents, metadatas, ids = [], [], []

    total = len(transcript)
    for i, seg in enumerate(transcript):
        ts = seg["start"]
        nearest_change = min(change_times, key=lambda t: abs(t - ts), default=None)
        has_visual_change = nearest_change is not None and abs(nearest_change - ts) < 6

        snippet = get_context_window(transcript, ts)

        visual_summary = ""
        if has_visual_change and nearest_change in keyframe_map:
            frame_path = keyframe_map[nearest_change].get("frame_path", "")
            if frame_path and os.path.exists(frame_path):
                print(f"  Summarizing keyframe at {nearest_change}s... ({i+1}/{total})")
                visual_summary = summarize_keyframe(frame_path, snippet)

        combined = f"{seg['text']} {visual_summary}".strip()

        documents.append(combined)
        metadatas.append({
            "start": seg["start"],
            "end": seg["end"],
            "text": seg["text"],
            "visual_summary": visual_summary,
            "has_visual_change": int(has_visual_change),
            "nearest_change_ts": nearest_change if nearest_change else -1
        })
        ids.append(f"seg_{i}")

    embeddings = model.encode(documents).tolist()
    collection.upsert(documents=documents, embeddings=embeddings, metadatas=metadatas, ids=ids)

    with open("data/index_meta.json", "w") as f:
        json.dump({"total_segments": len(documents)}, f)

def search(query: str, n_results: int = 5) -> list[dict]:
    collection = _get_collection()
    model = _get_model()

    embedding = model.encode([query]).tolist()
    results = collection.query(query_embeddings=embedding, n_results=n_results)

    hits = []
    for i, doc in enumerate(results["documents"][0]):
        meta = results["metadatas"][0][i]
        hits.append({
            "text": meta.get("text", doc),
            "visual_summary": meta.get("visual_summary", ""),
            "start": meta["start"],
            "end": meta["end"],
            "has_visual_change": meta["has_visual_change"],
            "score": results["distances"][0][i]
        })

    return hits
