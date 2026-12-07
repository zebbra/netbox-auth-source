# Demo users, each with a token. Rerunning resets them.
#   alice, frank  local password
#   bob           no password (LDAP / SSO: unusable '!...')
#   dave          empty password, as the remote header backend creates users
#   carol, erin   no password, linked to oidc
from social_django.models import UserSocialAuth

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
}

User.objects.filter(username__in=USERS).delete()
for name, (password, uid, backend) in USERS.items():
    user = User.objects.create_user(name, email=f'{name}@example.com', password=password,
                                    first_name=name.title())
    if name == 'dave':
        user.password = ''  # RemoteUserBackend creates users with get_or_create: empty password
        user.save()
    if uid:
        UserSocialAuth.objects.create(user=user, provider='oidc', uid=uid)
    token = Token(user=user, description=f'{name} automation')
    token.save()
    print(f'{name:6} token {token.pk}')

admin = User.objects.get(username='admin')
if not admin.tokens.exists():
    Token(user=admin, description='admin').save()
print('seeded')
