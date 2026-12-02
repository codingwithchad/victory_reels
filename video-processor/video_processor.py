# video_processor.py

import subprocess
from pathlib import Path

def transcode_video(input_path: str, output_path: str):
    """
    Transcode the input video into H.264/AAC MP4 optimized for mobile playback.
    Raises RuntimeError on ffmpeg failure.
    """
    # ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        "ffmpeg",
        "-y",                         # overwrite without asking
        "-i", input_path,             # input file
        "-c:v", "libx264",            # video codec
        "-vf", "scale=720:-2",        # scale to 720p, keeping aspect ratio
        "-preset", "fast",            # speed/quality tradeoff
        "-crf", "23",                 # quality (lower is better)
        "-c:a", "aac",                # audio codec
        "-b:a", "128k",               # audio bitrate
        "-movflags", "+faststart",    # allow progressive streaming        
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"FFmpeg failed:\n{result.stderr}")
