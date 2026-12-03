import logging
import os
import requests
from celery import shared_task
from django.conf import settings
from django.core.files.storage import default_storage, FileSystemStorage

logger = logging.getLogger(__name__)


def _windows_to_wsl_path(win_path):
    if ":" in win_path:
        drive, rest = win_path.split(":", 1)
        rest = rest.lstrip("\\/").replace("\\", "/")
        return f"/mnt/{drive.lower()}/{rest}"
    return win_path


def _is_local_storage():
    """Return True when using local FileSystemStorage (not S3/cloud)."""
    return isinstance(default_storage, FileSystemStorage)


def _save_processed_file(video, processed_rel):
    """
    Point video.processed_file at the transcoded output.

    - Local storage: the processor already wrote the file inside MEDIA_ROOT, so we
      just update the field name — no copy needed.
    - Cloud storage (S3/R2): the processor wrote to a shared volume at MEDIA_ROOT;
      we open that file and upload it via django-storages, then update the field.
    """
    if _is_local_storage():
        video.processed_file.name = processed_rel
    else:
        from django.core.files import File
        local_path = os.path.join(str(settings.MEDIA_ROOT), processed_rel)
        storage_key = f'processed_videos/{os.path.basename(processed_rel)}'
        with open(local_path, 'rb') as fh:
            video.processed_file.save(storage_key, File(fh), save=False)


@shared_task(bind=True, max_retries=3, default_retry_delay=30)
def process_video(self, video_id, challenge_id, video_path, filename):
    """Send the raw video to the video processor and update ChallengeVideo on completion."""
    from api.models.video import ChallengeVideo
    from api.models.challenge import VictoryReel

    try:
        video = ChallengeVideo.objects.get(pk=video_id)
    except ChallengeVideo.DoesNotExist:
        logger.error("process_video: ChallengeVideo %s not found", video_id)
        return

    video_path = _windows_to_wsl_path(video_path)
    payload = {
        "video_id": video_id,
        "challenge_id": challenge_id,
        "video_path": video_path,
        "filename": filename,
    }

    try:
        resp = requests.post(settings.VIDEO_PROCESSOR_URL, json=payload, timeout=300)
        resp.raise_for_status()
        data = resp.json()
        processed_rel = data.get('processed_path')
        if not processed_rel:
            raise ValueError("Missing 'processed_path' in processor response")

        _save_processed_file(video, processed_rel)
        video.status = ChallengeVideo.STATUS_PROCESSED
        video.save(update_fields=['processed_file', 'status'])

        VictoryReel.objects.create(
            challenge=video.challenge,
            user=video.user,
            video=video.processed_file,
            caption=video.caption,
            detected_reps=video.detected_reps,
            claimed_reps=video.claimed_reps,
            rep_timestamps=video.rep_timestamps,
            share_with_gym=video.share_with_gym,
        )
        logger.info("process_video: video %s processed successfully", video_id)

    except Exception as exc:
        logger.error("process_video: failed for %s: %s", video_id, exc)
        try:
            raise self.retry(exc=exc)
        except self.MaxRetriesExceededError:
            video.status = ChallengeVideo.STATUS_FAILED
            video.save(update_fields=['status'])
