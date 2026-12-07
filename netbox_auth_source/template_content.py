from netbox.plugins import PluginTemplateExtension

from .lookup import source_for
from .models import AuthSource
from .source import has_password
from .tables import badge


def _context(user):
    from social_django.models import UserSocialAuth

    source = source_for(user)
    return {
        'auth_user': user,
        'source': source,
        'source_badge': badge(source),
        'recorded': AuthSource.objects.filter(user=user).first(),
        'social': UserSocialAuth.objects.filter(user=user).order_by('provider'),
        'usable_password': has_password(user.password),
    }


class UserAuthSource(PluginTemplateExtension):
    models = ['users.user']

    def right_page(self):
        return self.render('netbox_auth_source/panel.html', extra_context=_context(self.context['object']))


class TokenAuthSource(PluginTemplateExtension):
    models = ['users.token']

    def right_page(self):
        return self.render('netbox_auth_source/panel.html', extra_context=_context(self.context['object'].user))


template_extensions = [UserAuthSource, TokenAuthSource]
