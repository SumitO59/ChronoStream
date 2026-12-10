import cv2
import json
import os
import numpy as np
from PIL import Image
import imagehash
from skimage.metrics import structural_similarity as ssim
from dotenv import load_dotenv

load_dotenv()

def _phash_distance(img1_bgr, img2_bgr):
    pil1 = Image.fromarray(cv2.cvtColor(img1_bgr, cv2.COLOR_BGR2RGB))
    pil2 = Image.fromarray(cv2.cvtColor(img2_bgr, cv2.COLOR_BGR2RGB))
    return imagehash.phash(pil1) - imagehash.phash(pil2)

def _ssim_score(img1_bgr, img2_bgr):
    g1 = cv2.cvtColor(img1_bgr, cv2.COLOR_BGR2GRAY)
    g2 = cv2.cvtColor(img2_bgr, cv2.COLOR_BGR2GRAY)
    h, w = min(g1.shape[0], g2.shape[0]), min(g1.shape[1], g2.shape[1])
    g1 = cv2.resize(g1, (w, h))
    g2 = cv2.resize(g2, (w, h))
    score, _ = ssim(g1, g2, full=True)
    return score

def detect_changes(frames: list[dict]) -> list[dict]:
    phash_threshold = int(os.getenv("PHASH_THRESHOLD", 10))
    ssim_threshold = float(os.getenv("SSIM_THRESHOLD", 0.85))

    prev_img = None
    keyframes = []

    for f in frames:
        img = cv2.imread(f["frame_path"])
        if img is None:
            continue

        if prev_img is None:
            keyframes.append({**f, "change_score": 1.0, "change_type": "first_frame"})
            prev_img = img
            continue

        ph_dist = _phash_distance(img, prev_img)
        sim = _ssim_score(img, prev_img)

        is_keyframe = ph_dist >= phash_threshold or sim < ssim_threshold

        if is_keyframe:
            change_type = "visual_shift" if sim < ssim_threshold else "content_change"
            keyframes.append({
                **f,
                "change_score": round(float(1 - sim), 3),
                "phash_distance": int(ph_dist),
                "change_type": change_type
            })
            prev_img = img

    with open("data/visual_changes.json", "w") as f:
        json.dump(keyframes, f, indent=2)

    print(f"  {len(frames)} frames → {len(keyframes)} keyframes kept")
    return keyframes
