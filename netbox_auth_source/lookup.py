"""Sources of many users at once: three queries, whatever the number of users."""
from collections import defaultdict

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import is_password_usable
from social_django.models import UserSocialAuth

from .models import AuthSource
from .source import classify


def sources_for(user_ids):
    """{user pk: Source} for the given user pks."""
    ids = {pk for pk in user_ids if pk is not None}
    if not ids:
        return {}
    recorded = dict(AuthSource.objects.filter(user_id__in=ids).values_list('user_id', 'backend'))
    providers = defaultdict(list)
    for user_id, provider in UserSocialAuth.objects.filter(user_id__in=ids).values_list('user_id', 'provider'):
        providers[user_id].append(provider)
    passwords = dict(get_user_model().objects.filter(pk__in=ids).values_list('pk', 'password'))
    backends = tuple(getattr(settings, 'AUTHENTICATION_BACKENDS', ()))
    header = bool(getattr(settings, 'REMOTE_AUTH_ENABLED', False))
    return {
        pk: classify(
            backend=recorded.get(pk, ''),
            providers=providers.get(pk, ()),
            usable_password=is_password_usable(passwords.get(pk)),
            configured_backends=backends,
            header_enabled=header,
        )
        for pk in ids
    }


def source_for(user):
    return sources_for([user.pk]).get(user.pk)
