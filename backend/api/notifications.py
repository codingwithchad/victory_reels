"""
FCM push notification helpers and Django signal handlers.

FCM is only initialised when FCM_CREDENTIALS_FILE is set in settings.
When the file is absent (local dev / tests) notifications are no-ops.
"""
import logging

from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

logger = logging.getLogger(__name__)

# ── FCM initialisation ────────────────────────────────────────────────────────

_fcm_app = None


def _get_fcm_app():
    """Return the initialised firebase_admin App, or None if FCM is not configured."""
    global _fcm_app
    if _fcm_app is not None:
        return _fcm_app

    credentials_file = getattr(settings, 'FCM_CREDENTIALS_FILE', '')
    if not credentials_file:
        return None

    try:
        import firebase_admin
        from firebase_admin import credentials as fb_credentials

        if not firebase_admin._apps:
            cred = fb_credentials.Certificate(credentials_file)
            _fcm_app = firebase_admin.initialize_app(cred)
        else:
            _fcm_app = firebase_admin.get_app()
    except Exception as exc:
        logger.error("FCM init failed: %s", exc)
        _fcm_app = None

    return _fcm_app


# ── Push send helper ──────────────────────────────────────────────────────────

def send_push(user, title: str, body: str, data: dict | None = None):
    """
    Send an FCM push notification to all registered devices for *user*,
    and store a Notification record.

    Silently skips if FCM is not configured.
    """
    from api.models.notification import DeviceToken, Notification

    notification_type = (data or {}).get('type', 'general')
    Notification.objects.create(
        user=user,
        notification_type=notification_type,
        title=title,
        body=body,
        data=data or {},
    )

    app = _get_fcm_app()
    if app is None:
        return  # FCM not configured — in-app record only

    tokens = list(
        DeviceToken.objects.filter(user=user).values_list('token', flat=True)
    )
    if not tokens:
        return

    try:
        from firebase_admin import messaging

        message = messaging.MulticastMessage(
            notification=messaging.Notification(title=title, body=body),
            data={k: str(v) for k, v in (data or {}).items()},
            tokens=tokens,
        )
        response = messaging.send_each_for_multicast(message, app=app)
        logger.info(
            "FCM sent to %s: %d success, %d failure",
            user.username,
            response.success_count,
            response.failure_count,
        )

        # Remove tokens that have been unregistered / invalid
        for idx, resp in enumerate(response.responses):
            if not resp.success:
                err = resp.exception
                if err and hasattr(err, 'code') and err.code in (
                    'registration-token-not-registered',
                    'invalid-registration-token',
                ):
                    DeviceToken.objects.filter(token=tokens[idx]).delete()

    except Exception as exc:
        logger.error("FCM send failed for user %s: %s", user.username, exc)


# ── Signal handlers ───────────────────────────────────────────────────────────

@receiver(post_save, sender='api.FriendRequest')
def on_friend_request(sender, instance, created, **kwargs):
    if not created:
        return
    send_push(
        user=instance.receiver,
        title='New friend request',
        body=f'{instance.sender.username} wants to be your friend.',
        data={'type': 'friend_request', 'sender_id': str(instance.sender.pk)},
    )


@receiver(post_save, sender='api.ChallengeInvite')
def on_challenge_invite(sender, instance, created, **kwargs):
    if not created:
        return
    send_push(
        user=instance.recipient,
        title='Challenge invite',
        body=f'{instance.sender.username} invited you to "{instance.challenge.title}".',
        data={
            'type': 'challenge_invite',
            'challenge_id': str(instance.challenge.pk),
            'sender_id': str(instance.sender.pk),
        },
    )


def notify_reel_posted(instance):
    """Notify the uploader's friends that a Victory Reel was posted.

    Called by the worker when processing succeeds (api/tasks.py), not from a
    post_save signal: the row exists from the moment of upload, but it only
    becomes a posted reel once it's processed.
    """
    from api.models.friendship import Friendship

    # Friendship stores the pair as user1/user2 (either order)
    friend_ids = set(
        list(Friendship.objects.filter(user1=instance.user).values_list('user2_id', flat=True)) +
        list(Friendship.objects.filter(user2=instance.user).values_list('user1_id', flat=True))
    )

    from django.contrib.auth import get_user_model
    User = get_user_model()

    from api.views.visibility import user_can_view_challenge_content

    # The challenge's coaches hear about attempts whose counts disagree:
    # those land on their shared review list (api/views/coach_views.py).
    coaches = instance.challenge.coaches.exclude(pk=instance.user_id) \
        if instance.counts_disagree else []
    for coach in coaches:
        send_push(
            user=coach,
            title='Attempt to review',
            body=(f'{instance.user.username} claimed {instance.claimed_reps}; '
                  f'the counter saw {instance.detected_reps or 0} in "{instance.challenge.title}".'),
            data={
                'type': 'reel_needs_review',
                'challenge_id': str(instance.challenge.pk),
                'reel_id': str(instance.pk),
            },
        )

    for friend in User.objects.filter(pk__in=friend_ids):
        # Don't reveal a private challenge to friends who can't see it.
        if not user_can_view_challenge_content(friend, instance.challenge):
            continue
        send_push(
            user=friend,
            title='New Victory Reel',
            body=f'{instance.user.username} posted a Victory Reel in "{instance.challenge.title}".',
            data={
                'type': 'victory_reel',
                'challenge_id': str(instance.challenge.pk),
                'reel_id': str(instance.pk),
            },
        )


def notify_reel_reviewed(reel):
    """Tell the athlete the coach ruled on their attempt."""
    if reel.claimed_reps is not None and reel.verified_reps != reel.claimed_reps:
        body = (f'Your coach counted {reel.verified_reps} (you entered '
                f'{reel.claimed_reps}) in "{reel.challenge.title}".')
    else:
        body = f'Your coach confirmed {reel.verified_reps} in "{reel.challenge.title}".'
    if reel.review_note:
        body += f' Note: {reel.review_note}'
    send_push(
        user=reel.user,
        title='Attempt reviewed',
        body=body,
        data={
            'type': 'reel_reviewed',
            'challenge_id': str(reel.challenge_id),
            'reel_id': str(reel.pk),
        },
    )
