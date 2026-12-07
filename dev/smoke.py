# Light variant end to end: columns on users and tokens, detail panels, export.
#   docker compose exec netbox sh -c "/opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py shell < /demo/smoke.py"
import re

from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext

from users.models import Token, User

failed = False


def check(cond, msg):
    global failed
    print(('ok   ' if cond else 'FAIL ') + msg)
    if not cond:
        failed = True


su = Client()
su.force_login(User.objects.get(username='admin'), backend='netbox.authentication.ObjectPermissionBackend')

expected = {  # username: (local password, sso)
    'alice': (True, '—'), 'bob': (False, '—'), 'carol': (False, 'oidc'),
    'dave': (False, '—'), 'erin': (False, 'oidc'), 'frank': (True, '—'),
}


def row(body, name):
    m = re.search(rf'>{name}</a>.*?</tr>', body, re.S)
    return m.group(0) if m else ''


r = su.get('/users/users/?per_page=100')
body = r.content.decode()
check(r.status_code == 200 and 'Local Password' in body and '>SSO<' in body, f'/users/users/ has the columns: {r.status_code}')
for name, (local, sso) in expected.items():
    html = row(body, name)
    mark = 'mdi-check-bold' in html if local else 'mdi-close-thick' in html
    check(mark and f'<td >{sso}</td>' in html.replace('<td>', '<td >'), f'users list {name}: local={local} sso={sso}')

r = su.get('/users/tokens/?per_page=100')
body = r.content.decode()
check(r.status_code == 200 and 'Owner Local Password' in body and 'Owner SSO' in body, '/users/tokens/ has the columns')
check(body.count('>oidc<') == 2, 'tokens list: two owners on oidc')

with CaptureQueriesContext(connection) as q:
    su.get('/users/users/?per_page=100')
n = sum('social_auth_usersocialauth' in x['sql'] for x in q.captured_queries)
check(n == 1, f'users list: {n} SSO query for the column')

carol = User.objects.get(username='carol')
r = su.get(f'/users/users/{carol.pk}/')
check(r.status_code == 200 and 'carol@example.com' in r.content.decode(), 'user detail panel shows the SSO link')
token = Token.objects.filter(user=carol).first()
r = su.get(f'/users/tokens/{token.pk}/')
check(r.status_code == 200 and 'carol@example.com' in r.content.decode(), 'token detail panel shows the owner')

r = su.get('/users/users/?export=table')
check(r.status_code == 200 and 'oidc' in r.content.decode(), 'CSV export has the SSO providers')

print('SMOKE FAILED' if failed else 'SMOKE OK')
