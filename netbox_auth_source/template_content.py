from netbox.plugins import PluginTemplateExtension

from .lookup import source_for
from .models import AuthSource
from .source import has_password
from .tables import badge


def _sso_configured():
    from django.conf import settings

    return any(b.startswith('social_core.') for b in settings.AUTHENTICATION_BACKENDS)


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
        'sso_configured': _sso_configured(),
    }


TOKEN_COLUMNS = ('token', 'description', 'enabled', 'write_enabled', 'expires', 'last_used', 'actions')


def _tokens_table(user, request):
    from users.models import Token
    from users.tables import TokenTable

    tokens = Token.objects.restrict(request.user, 'view').filter(user=user).order_by('-created')
    table = TokenTable(tokens, orderable=False)
    table._set_columns(TOKEN_COLUMNS)
    return table


class UserAuthSource(PluginTemplateExtension):
    models = ['users.user']

    def right_page(self):
        user = self.context['object']
        html = self.render('netbox_auth_source/panel.html', extra_context=_context(user))
        request = self.context['request']
        if request.user.has_perm('users.view_token'):
            html += self.render('netbox_auth_source/tokens.html', extra_context={
                'auth_user': user, 'tokens_table': _tokens_table(user, request),
            })
        return html


class TokenAuthSource(PluginTemplateExtension):
    models = ['users.token']

    def right_page(self):
        return self.render('netbox_auth_source/panel.html', extra_context=_context(self.context['object'].user))


template_extensions = [UserAuthSource, TokenAuthSource]
