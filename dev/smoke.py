# End to end in NetBox: recording on login, columns, detail panels, export and the command.
#   docker compose exec netbox sh -c "/opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py shell < /demo/smoke.py"
import io
import re

from django.core.management import call_command
from django.test import Client

from netbox_auth_source.models import AuthSource
from users.models import Token, User

failed = False


def check(cond, msg):
    global failed
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        failed = True


def badges(html):
    # (color, label); derived ones have the light classes, e.g. bg-blue-lt
    return [(c1 or c2, label) for c1, c2, label in
            re.findall(r'class="badge (?:text-bg-(\w+)|bg-(\w+)-lt)" title="[^"]*">([^<]+)<', html)]


admin = User.objects.get(username='admin')
su = Client()
su.force_login(admin, backend='netbox.authentication.ObjectPermissionBackend')
check(AuthSource.objects.get(user=admin).backend.endswith('ObjectPermissionBackend'), 'login records the backend')

# Login via LDAP records LDAP for bob (was derived "LDAP?")
AuthSource.objects.filter(user__username='bob').delete()
Client().force_login(User.objects.get(username='bob'), backend='netbox.authentication.LDAPBackend')
check(AuthSource.objects.get(user__username='bob').backend == 'netbox.authentication.LDAPBackend',
      'LDAP login recorded for bob')

expected = {
    'alice': 'Local?', 'bob': 'LDAP', 'carol': 'SSO (oidc)?', 'dave': 'LDAP', 'erin': 'SSO (oidc)', 'frank': 'Local',
    'gina': 'OIDC (proxy)?',
}

# User list: one badge per user, default column without table config
r = su.get('/users/users/?per_page=100')
body = r.content.decode()
check(r.status_code == 200 and 'Auth Source' in body, f'/users/users/ has the column: {r.status_code}')
for name, label in expected.items():
    row = re.search(rf'>{name}</a>.*?</tr>', body, re.S)
    got = badges(row.group(0)) if row else []
    check(any(b[1] == label for b in got), f'users list {name}: {label} (got {got})')

# Token list: owner's source
r = su.get('/users/tokens/?per_page=100')
body = r.content.decode()
check(r.status_code == 200 and 'Owner Auth Source' in body, f'/users/tokens/ has the column: {r.status_code}')
got = [b[1] for b in badges(body)]
for label in expected.values():
    check(label in got, f'tokens list shows {label}')

# Few queries regardless of the number of rows
from django.db import connection
from django.test.utils import CaptureQueriesContext

with CaptureQueriesContext(connection) as q:
    su.get('/users/users/?per_page=100')
n = sum('netbox_auth_source' in x['sql'] or 'social_auth_usersocialauth' in x['sql'] for x in q.captured_queries)
check(n <= 2, f'users list: {n} lookup queries for the column')

# Detail pages: panel
dave = User.objects.get(username='dave')
r = su.get(f'/users/users/{dave.pk}/')
body = r.content.decode()
check(r.status_code == 200 and 'Authentication' in body and 'LDAPBackend' in body, 'user detail panel')
carol = User.objects.get(username='carol')
r = su.get(f'/users/users/{carol.pk}/')
body = r.content.decode()
check('carol@example.com' in body and 'derived' in body, 'user detail panel: SSO link, derived')
token = Token.objects.filter(user=carol).first()
r = su.get(f'/users/tokens/{token.pk}/')
check(r.status_code == 200 and 'SSO (oidc)?' in r.content.decode(), 'token detail panel shows the owner')

# Token list on the user page, only the user's own tokens
r = su.get(f'/users/users/{carol.pk}/')
body = r.content.decode()
carol_tokens = list(Token.objects.filter(user=carol))
other = Token.objects.exclude(user=carol).first()
check('API Tokens' in body and all(f'/users/tokens/{t.pk}/' in body for t in carol_tokens)
      and f'/users/tokens/{other.pk}/' not in body, 'user page lists their tokens')
check(f'/users/tokens/?user_id={carol.pk}' in body, 'user page links to all their tokens')
r = Client()
viewer = User.objects.get_or_create(username='smoke-viewer')[0]
from users.models import ObjectPermission
from core.models import ObjectType
perm = ObjectPermission.objects.get_or_create(name='smoke view users', defaults={'actions': ['view']})[0]
perm.object_types.set([ObjectType.objects.get_for_model(User)])
perm.users.set([viewer])
r.force_login(viewer, backend='netbox.authentication.ObjectPermissionBackend')
resp = r.get(f'/users/users/{carol.pk}/')
# NetBox lets every user view their own tokens only: no token of carol may show up
check(resp.status_code == 200 and not any(f'/users/tokens/{t.pk}/' in resp.content.decode() for t in carol_tokens),
      f'other users only see tokens they may view: {resp.status_code}')
perm.delete()
viewer.delete()

# Export of the current view includes the label
r = su.get('/users/users/?export=table')
check(r.status_code == 200 and 'SSO (oidc)?' in r.content.decode(), 'CSV export has the label')

# A user with their own column config still works (column off)
frank = User.objects.get(username='frank')
frank.is_staff = frank.is_superuser = True
frank.save()
frank.config.set('tables.UserTable.columns', ['username', 'email'], commit=True)
c = Client()
c.force_login(frank)
r = c.get('/users/users/')
# (the column name is still listed in the table config dialog)
check(r.status_code == 200 and not badges(r.content.decode()), 'own table config without the column')
r = c.get('/users/users/?include_columns=auth_source')
check(r.status_code == 200 and badges(r.content.decode()), 'include_columns=auth_source')
frank.is_staff = frank.is_superuser = False
frank.save()
frank.config.clear('tables.UserTable.columns', commit=True)
AuthSource.objects.filter(user=frank).update(backend='netbox.authentication.ObjectPermissionBackend')

# A real password login through the login form (LDAP is tried first and fails here)
AuthSource.objects.filter(user__username='alice').delete()
r = Client().post('/login/', {'username': 'alice', 'password': 'alice'})
rec = AuthSource.objects.filter(user__username='alice').first()
check(r.status_code == 302 and rec and rec.backend.endswith('ObjectPermissionBackend'),
      f'form login records the local backend: {r.status_code} {rec}')
AuthSource.objects.filter(user__username='alice').delete()

# Header login (OIDC proxy): recorded, with the configured label, no local password
gina = User.objects.get(username='gina')
r = su.get(f'/users/users/{gina.pk}/')
check('mdi-close-thick' in r.content.decode().split('Local password')[1][:300], 'empty password is no local password')
Client().force_login(gina, backend='netbox.authentication.RemoteUserBackend')
r = su.get('/users/users/?per_page=100')
row = re.search(r'>gina</a>.*?</tr>', r.content.decode(), re.S).group(0)
check(('orange', 'OIDC (proxy)') in badges(row), f'header login recorded with the label: {badges(row)}')
AuthSource.objects.filter(user=gina).delete()

# Local Password column on users and tokens
r = su.get('/users/users/?per_page=100')
body = r.content.decode()
for name, local in (('alice', True), ('bob', False), ('gina', False)):
    row = re.search(rf'>{name}</a>.*?</tr>', body, re.S).group(0)
    mark = 'mdi-check-bold' in row if local else 'mdi-close-thick' in row
    check(mark, f'users list {name}: local password {local}')
r = su.get('/users/tokens/?per_page=100')
check('Owner Local Password' in r.content.decode(), 'tokens list: owner local password column')

# Derived badges are light, recorded ones solid
r = su.get('/users/users/?per_page=100')
body = r.content.decode()
check('class="badge bg-blue-lt"' in re.search(r'>alice</a>.*?</tr>', body, re.S).group(0), 'derived badge is light')
check('class="badge text-bg-purple"' in re.search(r'>dave</a>.*?</tr>', body, re.S).group(0), 'recorded badge is solid')

# Management command
out = io.StringIO()
call_command('auth_sources', stdout=out)
check('SSO (oidc)?' in out.getvalue() and 'dave' in out.getvalue(), 'auth_sources command')
out = io.StringIO()
call_command('auth_sources', '--tokens', stdout=out)
check('carol automation' in out.getvalue(), 'auth_sources --tokens')

# Local Password sorts: without a password first, then with one
def order_of(body, names):
    pos = {n: body.find(f'>{n}</a>') for n in names}
    return sorted(names, key=pos.get)

for url in ('/users/users/?per_page=100&sort=local_password', '/users/tokens/?per_page=100&sort=local_password'):
    r = su.get(url)
    got = order_of(r.content.decode(), ['alice', 'bob', 'frank', 'gina'])
    check(r.status_code == 200 and got[-2:] == ['alice', 'frank'], f'{url.split("?")[0]} sorts by local password: {got}')
r = su.get('/users/users/?per_page=100&sort=-local_password')
got = order_of(r.content.decode(), ['alice', 'bob', 'frank', 'gina'])
check(got[:2] == ['alice', 'frank'], f'descending: local passwords first: {got}')

# Plugin page shows URL and license (NetBox fills them only from its online catalog)
r = su.get('/core/plugins/netbox_auth_source/')
body = r.content.decode()
check(r.status_code == 200 and 'https://github.com/zebbra/netbox-auth-source' in body and '>MIT<' in body,
      f'plugin page has URL and license: {r.status_code}')

print('SMOKE FAILED' if failed else 'SMOKE OK')
