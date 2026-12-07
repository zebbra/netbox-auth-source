# Demo users of every auth source, each with a token. Rerunning resets them.
#   local      alice  password, no login recorded  -> "Local?"
#   ldap       bob    no password, LDAP configured -> "LDAP?"
#   sso        carol  linked to oidc               -> "SSO (oidc)?"
#   recorded   dave   logged in via LDAP           -> "LDAP"
#   recorded   erin   logged in via OIDC           -> "SSO (oidc)"
#   recorded   frank  LDAP user with a password, last logged in locally -> "Local"
#   header     gina   empty password, as the remote header backend creates users -> "OIDC (proxy)?"
from django.utils import timezone
from social_django.models import UserSocialAuth

from netbox_auth_source.models import AuthSource
from users.models import Token, User

LDAP = 'netbox.authentication.LDAPBackend'
OIDC = 'social_core.backends.open_id_connect.OpenIdConnectAuth'
LOCAL = 'netbox.authentication.ObjectPermissionBackend'

USERS = {
    # username: (password, sso uid, recorded backend)
    'alice': ('alice', None, None),
    'bob': (None, None, None),
    'carol': (None, 'carol@example.com', None),
    'dave': (None, None, LDAP),
    'erin': (None, 'erin@example.com', OIDC),
    'frank': ('frank', None, LOCAL),
    'gina': ('', None, None),
}

User.objects.filter(username__in=USERS).delete()
for name, (password, uid, backend) in USERS.items():
    user = User.objects.create_user(name, email=f'{name}@example.com', password=password,
                                    first_name=name.title())
    if password == '':
        user.password = ''  # RemoteUserBackend creates users with get_or_create: empty password
        user.save()
    if uid:
        UserSocialAuth.objects.create(user=user, provider='oidc', uid=uid)
    if backend:
        AuthSource.objects.create(user=user, backend=backend, last_login=timezone.now())
    token = Token(user=user, description=f'{name} automation')
    token.save()
    print(f'{name:6} token {token.pk}')

admin = User.objects.get(username='admin')
if not admin.tokens.exists():
    Token(user=admin, description='admin').save()
print('seeded')
