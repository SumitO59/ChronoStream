# ChronoStream

ChronoStream is an AI-powered desktop application that transforms long videos into an interactive, searchable timeline. Instead of scrubbing through hours of content, users can search for concepts, jump directly to relevant moments, visualize scene changes, and navigate automatically generated chapters—all while keeping processing entirely local.

Built with Faster-Whisper, OpenCV, ChromaDB, Ollama/EasyOCR, and Flet, ChronoStream combines speech understanding, computer vision, and semantic search into a single offline desktop experience.

---

## Features

### AI Speech Transcription
- Local transcription using Faster-Whisper
- Timestamped transcript generation
- No cloud APIs or external services required

### Smart Visual Change Detection
- Samples frames at configurable intervals
- Uses SSIM and perceptual hashing (pHash)
- Filters duplicate frames automatically
- Detects slide transitions, scene changes, and visual shifts

### Semantic Video Search
- Natural language search over the transcript
- ChromaDB vector indexing
- Jump directly to matching timestamps
- Highlights matching regions on the timeline

### Interactive Timeline
- Timeline markers for important events
- Hover tooltips showing:
  - Speech context
  - Visual context
- Visual indicators for:
  - Speech
  - Visual changes
  - Search matches

### Automatic Chapter Generation
- Detects topic transitions
- Generates clickable chapters automatically
- Makes long lectures and tutorials easier to navigate

### Local Video Processing
- Supports local video files
- Supports YouTube URLs through yt-dlp
- Downloads lower-resolution copies for faster processing

### Privacy First
- Runs completely offline after downloading videos
- No API keys required
- No user data leaves the machine

---

## Tech Stack

### Machine Learning
- Faster-Whisper
- Sentence Transformers
- ChromaDB

### Computer Vision
- OpenCV
- SSIM
- Perceptual Hashing (pHash)

### OCR & Vision
- Ollama Vision
- EasyOCR

### Desktop UI
- Flet

### Utilities
- FFmpeg
- yt-dlp
- Python

---

## Project Structure

```
ChronoStream/
│
├── core/
│   ├── ingestion.py
│   ├── transcriber.py
│   ├── frame_sampler.py
│   ├── change_detector.py
│   ├── summarizer.py
│   ├── chapters.py
│   └── indexer.py
│
├── ui/
│   ├── app.py
│   ├── player.py
│   ├── timeline.py
│   └── chapters_panel.py
│
├── data/
├── requirements.txt
├── main.py
└── README.md
```

---

## Installation

Clone the repository

```bash
git clone https://github.com/SumitO59/ChronoStream.git
cd ChronoStream
```

Create a virtual environment

```bash
python -m venv venv
```

Activate it

### Windows

```bash
venv\Scripts\activate
```

### Linux / macOS

```bash
source venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Install FFmpeg and ensure it is available in your system PATH.

Install Ollama if visual summarization is enabled.

---

## Usage

Launch the application

```bash
python main.py
```

You can either:

- Select a local video
- Paste a YouTube URL

ChronoStream automatically:

1. Downloads the video (if a URL is provided)
2. Extracts audio
3. Generates a transcript
4. Detects visual changes
5. Builds a semantic search index
6. Creates chapters
7. Opens the interactive desktop interface

---

## Supported Formats

### Video
- MP4
- MKV
- AVI
- MOV
- WEBM

### Input Sources
- Local files
- YouTube URLs

---

## How It Works

### Audio Pipeline

- Extract audio
- Transcribe using Faster-Whisper
- Generate timestamped transcript

### Vision Pipeline

- Sample frames
- Detect visual changes
- Remove duplicate frames using SSIM and pHash

### Context Layer

- Match transcript with keyframes
- Generate concise visual summaries
- Store searchable metadata

### Semantic Search

- Create sentence embeddings
- Store vectors in ChromaDB
- Retrieve the most relevant timestamps for natural language queries

---

## Example Search Queries

```
Where did the speaker explain the architecture?

Explain the authentication flow

When was the bug fixed?

Database normalization

Gradient descent

F1 pit stop strategy
```

---

## Future Improvements

- Live video support
- PDF export
- Multi-language transcription
- Speaker diarization
- GPU acceleration
- Collaborative annotations
- Video summarization
- Cloud synchronization

---

## License

This project is intended for educational and research purposes.

---
