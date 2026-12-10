import cv2
import json
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

def sample_frames(video_path: str, on_progress=None) -> list[dict]:
    interval = int(os.getenv("FRAME_INTERVAL", 5))
    output_dir = os.getenv("FRAMES_DIR", "./data/frames")
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    def _log(msg):
        print(msg, flush=True)
        if on_progress:
            on_progress(msg)

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    frame_interval = int(fps * interval)
    total_duration = total_frames / fps if fps > 0 else 0
    expected_samples = total_frames // frame_interval if frame_interval > 0 else 0

    if fps <= 0 or total_frames <= 0:
        cap.release()
        _log("  Frame sampler: could not read video properties")
        return []

    _log(f"Sampling frames every {interval}s (~{expected_samples} frames total)...")

    frame_data = []
    frame_idx = 0
    sampled = 0
    last_reported = -60

    while frame_idx < total_frames:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame_idx)
        ret, frame = cap.read()
        if not ret:
            break

        timestamp = round(frame_idx / fps, 2)
        path = os.path.join(output_dir, f"frame_{int(timestamp):06d}.jpg")
        cv2.imwrite(path, frame)
        frame_data.append({"timestamp": timestamp, "frame_path": path})

        sampled += 1
        if timestamp - last_reported >= 60:
            _log(f"  Frames: {sampled}/{expected_samples} ({int(timestamp // 60)}m{int(timestamp % 60):02d}s / {int(total_duration // 60)}m{int(total_duration % 60):02d}s)")
            last_reported = timestamp

        frame_idx += frame_interval

    cap.release()

    _log(f"  Frame sampling complete — {len(frame_data)} frames")

    with open("data/frames.json", "w") as f:
        json.dump(frame_data, f, indent=2)

    return frame_data
