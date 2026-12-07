import logging

from django.contrib.auth import BACKEND_SESSION_KEY
from django.contrib.auth.signals import user_logged_in
from django.db import DatabaseError, transaction
from django.dispatch import receiver
from django.utils import timezone

from .models import AuthSource

logger = logging.getLogger('netbox_auth_source')


@receiver(user_logged_in, dispatch_uid='netbox_auth_source_record')
def record_backend(sender, user, request, **kwargs):
    """Remember the backend of every interactive login. API token requests do not log in."""
    backend = getattr(user, 'backend', None)
    if not backend and request is not None and hasattr(request, 'session'):
        backend = request.session.get(BACKEND_SESSION_KEY)
    if not backend or not getattr(user, 'pk', None):
        return
    try:
        with transaction.atomic():
            AuthSource.objects.update_or_create(
                user_id=user.pk, defaults={'backend': backend, 'last_login': timezone.now()},
            )
    except DatabaseError:
        # Never let this break a login (e.g. before the migration ran)
        logger.exception('could not record the auth backend of %s', user)
