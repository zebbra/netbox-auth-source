from django.conf import settings
from django.db import models


class AuthSource(models.Model):
    """The authentication backend a user last logged in with (recorded on login)."""

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='auth_source')
    backend = models.CharField(max_length=255)
    last_login = models.DateTimeField()

    class Meta:
        verbose_name = 'auth source'

    def __str__(self):
        return f'{self.user}: {self.backend}'
