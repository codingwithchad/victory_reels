# main.py

import logging

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os
from pathlib import Path
from uuid import UUID
from video_processor import transcode_video

logger = logging.getLogger("video_processor")

class VideoJob(BaseModel):
    video_id: UUID
    challenge_id: UUID
    video_path: str
    filename: str

# 1) Base directories driven by env vars (override for S3!)
BASE_DIR            = Path(__file__).resolve().parent
RAW_MEDIA_ROOT      = Path(os.getenv(
    "RAW_MEDIA_ROOT",
    BASE_DIR.parent / "backend" / "media"
))
PROCESSED_MEDIA_ROOT = Path(os.getenv(
    "PROCESSED_MEDIA_ROOT",
    BASE_DIR.parent / "backend" / "media" / "processed_videos"
))

app = FastAPI()

@app.post("/process/")
def process_video_request(job: VideoJob):
    logger.info("Received job video_id=%s", job.video_id)
    # a) Resolve input file — and refuse anything outside RAW_MEDIA_ROOT, so a
    #    crafted job can't make ffmpeg read arbitrary files (e.g. ../../etc).
    input_rel = Path(job.video_path)
    candidate = input_rel if input_rel.is_absolute() else RAW_MEDIA_ROOT / input_rel
    input_path = candidate.resolve()
    if not input_path.is_relative_to(RAW_MEDIA_ROOT.resolve()):
        raise HTTPException(status_code=400, detail="Invalid video path")

    if not input_path.is_file():
        raise HTTPException(status_code=404, detail="Raw video not found")

    # b) Build output path
    output_filename = f"processed_{job.video_id}.mp4"
    PROCESSED_MEDIA_ROOT.mkdir(parents=True, exist_ok=True)
    output_path = PROCESSED_MEDIA_ROOT / output_filename

    try:
        transcode_video(str(input_path), str(output_path))

        # return a path **relative** to MEDIA_ROOT for Django to consume
        rel = Path("processed_videos") / output_filename
        return {
            "status": "success",
            "processed_path": str(rel)
        }

    except Exception:
        logger.exception("Transcode failed for video_id=%s", job.video_id)
        raise HTTPException(status_code=500, detail="Transcode failed")
