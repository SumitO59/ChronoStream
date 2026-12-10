import os
import subprocess
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

SUPPORTED_EXTENSIONS = {".mp4", ".mkv", ".avi", ".mov", ".webm"}


def is_url(source: str) -> bool:
    return source.startswith(("http://", "https://"))


def is_supported_file(path: str) -> bool:
    return Path(path).suffix.lower() in SUPPORTED_EXTENSIONS


def download_url(url: str, output_dir: str = "data/downloads", on_progress=None) -> str:
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    resolution = os.getenv("DOWNLOAD_RESOLUTION", "360")

    # Save using the YouTube video ID
    output_template = os.path.join(output_dir, "%(id)s.%(ext)s")

    def log(msg):
        print(msg, flush=True)
        if on_progress:
            on_progress(msg)

    log(f"Downloading YouTube video ({resolution}p)...")


    cmd = [
        "yt-dlp",
        "-f",
        (
            f"bestvideo[height<={resolution}][ext=mp4]+bestaudio[ext=m4a]/"
            f"bestvideo[height<={resolution}]+bestaudio/"
            f"best[height<={resolution}]/best"
        ),
        "--merge-output-format",
        "mp4",
        "--no-playlist",
        "--no-warnings",
        "-o",
        output_template,
        url,
    ]


    try:
        subprocess.run(
            cmd,
            check=True,
            text=True,
            capture_output=True,
        )
    except subprocess.CalledProcessError as e:
        raise RuntimeError(
            f"yt-dlp failed.\n\nSTDOUT:\n{e.stdout}\n\nSTDERR:\n{e.stderr}"
        )

    videos = sorted(
        Path(output_dir).glob("*.mp4"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )

    if not videos:
        raise RuntimeError(
            f"Download completed but no MP4 file was found in '{output_dir}'."
        )

    video_path = str(videos[0].resolve())

    log(f"Downloaded: {video_path}")

    return video_path


def resolve_source(source: str, on_progress=None) -> str:
    if is_url(source):
        return download_url(source, on_progress=on_progress)

    path = Path(source)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {source}")

    if not is_supported_file(source):
        raise ValueError(
            f"Unsupported file format: {path.suffix}\n"
            f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    return str(path.resolve())