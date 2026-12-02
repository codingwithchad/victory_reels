# Victory Reels 🎬 Video Processing Service

This microservice handles asynchronous video processing (e.g. transcoding .mp4 files) for the Victory Reels app.
This FastAPI service takes raw user‑uploaded videos and produces mobile‑ready MP4s for both iOS and Android.

## ▶️ Running Locally

### do this once

```bash

source .venv/bin/activate
 .\.venv\Scripts\Activate.ps1 # Powershell

pip install --upgrade pip
python.exe -m pip install --upgrade pip
pip install -r requirements.txt

```bash
export RAW_MEDIA_ROOT="/mnt/e/code/Victory Reels/Victory ReelsBackend/media"
export PROCESSED_MEDIA_ROOT="/mnt/e/code/Victory Reels/Victory ReelsBackend/media/processed_videos"

uvicorn main:app --host 127.0.0.1 --port 8000 --reload

```

Ensure `ffmpeg` is installed and `/media/` is mounted or accessible.

---

## Features

- Receives processing jobs via POST request
- Transcodes raw video uploads into mobile-optimized `.mp4`
- Saves processed files to the shared `/media/victory_reels/` folder
- Returns processed file path to Django API
- Future-ready for ML tasks like push-up counting

---

## 🏗 Project Structure

```
video-processor/
├── main.py                # FastAPI entry point
├── video_processor.py     # FFmpeg processing logic
└── pushup_counter/        # (Future) ML / Pose estimation modules
```

---

## 🧪 API Usage

### POST `/process/`

Request:

```json
{
  "video_id": 42,
  "challenge_id": 10,
  "video_path": "/media/raw_uploads/video_42.mp4",
  "filename": "video_42.mp4"
}
```

Response:

```json
{
  "status": "success",
  "processed_path": "victory_reels/processed_42.mp4"
}
```

TEST:

```bash
 curl -X POST http://127.0.0.1:8000/process/   -H "Content-Type: application/json"   -d '{"video_id":1,"challenge_id":3,"video_path":"/mnt/e/code/victoryreels/Victory ReelsBackend/media/victory_reels/pushup_test.mp4","filename":"pushup_test.mp4"}'
```

Response should look like this

```bash
{"status":"success","processed_path":"victory_reels/processed_1.mp4"}
```

---

## 🚢 Docker (optional)

If running in Docker:

```Dockerfile
FROM python:3.11-slim

RUN apt-get update && apt-get install -y ffmpeg

WORKDIR /app
COPY . /app

RUN pip install --no-cache-dir -r requirements.txt

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Then in `docker-compose.yml`:

- Mount shared `/media`
- Expose port 8000
