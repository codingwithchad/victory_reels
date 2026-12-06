# One table per attempt: the upload row (ChallengeVideo) already moved through
# UPLOADED -> PROCESSING -> PROCESSED, and the worker then copied it into a
# separate VictoryReel row for the feed. This folds the two together: the
# upload table becomes VictoryReel, and "posted" is status == PROCESSED.

import django.db.models.deletion
from django.db import migrations, models


def merge_reels_into_videos(apps, schema_editor):
    """Carry every existing reel over before its table is dropped.

    A reel the worker created matches its upload by challenge, user and the
    transcoded file; the reel's caption and share flag win, since that's what
    the feed showed. A reel with no upload behind it gets an upload row of its
    own, already PROCESSED, so it stays in the feed.
    """
    ChallengeVideo = apps.get_model('api', 'ChallengeVideo')
    VictoryReel = apps.get_model('api', 'VictoryReel')

    for reel in VictoryReel.objects.all().iterator():
        caption = reel.caption[:255] if reel.caption else reel.caption
        video = ChallengeVideo.objects.filter(
            challenge_id=reel.challenge_id,
            user_id=reel.user_id,
            processed_file=reel.video.name,
        ).first()
        if video is not None:
            video.caption = caption
            video.share_with_gym = reel.share_with_gym
            video.status = 'PROCESSED'
            video.save(update_fields=['caption', 'share_with_gym', 'status'])
            continue

        video = ChallengeVideo.objects.create(
            challenge_id=reel.challenge_id,
            user_id=reel.user_id,
            video_file=reel.video.name,
            processed_file=reel.video.name,
            status='PROCESSED',
            caption=caption,
            detected_reps=reel.detected_reps,
            claimed_reps=reel.claimed_reps,
            rep_timestamps=reel.rep_timestamps,
            share_with_gym=reel.share_with_gym,
        )
        # auto_now_add stamped "now"; keep the reel's real posting time.
        ChallengeVideo.objects.filter(pk=video.pk).update(created_at=reel.created_at)


def split_videos_into_reels(apps, schema_editor):
    """Reverse: give every processed upload its separate feed row again."""
    ChallengeVideo = apps.get_model('api', 'ChallengeVideo')
    VictoryReel = apps.get_model('api', 'VictoryReel')

    for video in ChallengeVideo.objects.filter(status='PROCESSED').iterator():
        reel = VictoryReel.objects.create(
            challenge_id=video.challenge_id,
            user_id=video.user_id,
            video=video.processed_file.name or video.video_file.name,
            caption=video.caption,
            detected_reps=video.detected_reps,
            claimed_reps=video.claimed_reps,
            rep_timestamps=video.rep_timestamps,
            share_with_gym=video.share_with_gym,
        )
        VictoryReel.objects.filter(pk=reel.pk).update(created_at=video.created_at)


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0002_visibility_opt_in'),
    ]

    operations = [
        migrations.RunPython(merge_reels_into_videos, split_videos_into_reels),
        migrations.DeleteModel(name='VictoryReel'),
        migrations.RenameModel(old_name='ChallengeVideo', new_name='VictoryReel'),
        migrations.AlterField(
            model_name='victoryreel',
            name='challenge',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='victory_reels',
                to='api.challenge',
            ),
        ),
    ]
