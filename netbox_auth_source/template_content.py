from netbox.plugins import PluginTemplateExtension

from .tables import has_password, sso_providers


def _context(user):
    from social_django.models import UserSocialAuth

    return {
        'auth_user': user,
        'usable_password': has_password(user.password),
        'providers': sso_providers([user.pk]).get(user.pk, []),
        'social': UserSocialAuth.objects.filter(user=user).order_by('provider'),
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
