import json
import os
from faster_whisper import WhisperModel
from dotenv import load_dotenv

load_dotenv()

def transcribe(video_path: str, output_path: str = "data/transcript.json", on_progress=None) -> list[dict]:
    model_size = os.getenv("WHISPER_MODEL", "base")

    def _log(msg):
        print(msg, flush=True)
        if on_progress:
            on_progress(msg)

    _log(f"Loading Whisper ({model_size})...")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    _log("Transcribing — this may take a few minutes...")

    # word_timestamps=False — removes the second alignment pass, ~2x faster
    # beam_size=1 — greedy decoding, fastest CPU path with minimal quality loss
    # vad_filter=True — skips silent sections, big speedup for videos with pauses
    segments_gen, info = model.transcribe(
        video_path,
        word_timestamps=False,
        beam_size=1,
        vad_filter=True,
    )

    duration = round(info.duration, 1)
    _log(f"  Duration: {int(duration // 60)}m {int(duration % 60)}s")

    timeline = []
    last_reported = -30

    for seg in segments_gen:
        timeline.append({
            "start": round(seg.start, 2),
            "end": round(seg.end, 2),
            "text": seg.text.strip()
        })
        if seg.start - last_reported >= 30:
            pct = int((seg.start / duration) * 100) if duration > 0 else 0
            _log(f"  Transcribing... {int(seg.start // 60)}m{int(seg.start % 60):02d}s / {int(duration // 60)}m{int(duration % 60):02d}s ({pct}%)")
            last_reported = seg.start

    _log(f"  Done — {len(timeline)} segments")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, "w") as f:
        json.dump(timeline, f, indent=2)

    return timeline
