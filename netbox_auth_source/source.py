"""
Where a user authenticates. Pure Python, no NetBox needed (see tests/test_source.py).

The backend a user last logged in with is exact; it is recorded on login (signals.py). For users
without a recorded login the source is derived from the password and the social auth links:
- a social auth link: SSO
- no usable password: LDAP or the remote header, whichever is configured
- a usable password: local
A derived source is marked as such, it can be wrong (e.g. an LDAP user an admin gave a password).
"""
from dataclasses import dataclass

LOCAL, LDAP, SSO, HEADER, REMOTE, OTHER = 'local', 'ldap', 'sso', 'header', 'remote', 'other'

COLORS = {LOCAL: 'blue', LDAP: 'purple', SSO: 'green', HEADER: 'orange', REMOTE: 'gray', OTHER: 'gray'}


@dataclass(frozen=True)
class Source:
    kind: str
    label: str
    exact: bool  # recorded at login, not derived
    backend: str = ''  # dotted path of the backend, if recorded

    @property
    def color(self):
        return COLORS.get(self.kind, 'gray')

    @property
    def display(self):
        return self.label if self.exact else f'{self.label}?'


def backend_kind(path):
    """Kind of an authentication backend by its dotted path."""
    name = path.rsplit('.', 1)[-1]
    if 'ldap' in path.lower():
        return LDAP
    if path.startswith('social_core.'):
        return SSO
    if name in ('RemoteUserBackend', 'RemoteUserBackendWithGroups') or 'RemoteUser' in name:
        return HEADER
    if name in ('ObjectPermissionBackend', 'ModelBackend', 'AllowAllUsersModelBackend'):
        return LOCAL
    return OTHER


def classify(*, backend='', providers=(), usable_password=True, configured_backends=(), header_enabled=False):
    """
    backend: dotted path recorded at the last login ('' if none)
    providers: social auth providers linked to the user (e.g. 'oidc')
    usable_password: whether the user has a usable password
    configured_backends: settings.AUTHENTICATION_BACKENDS
    header_enabled: settings.REMOTE_AUTH_ENABLED
    """
    providers = sorted(set(providers))
    if backend:
        kind = backend_kind(backend)
        label = {LOCAL: 'Local', LDAP: 'LDAP', HEADER: 'Remote header'}.get(kind)
        if kind == SSO:
            label = f"SSO ({', '.join(providers)})" if providers else f'SSO ({backend.rsplit(".", 1)[-1]})'
        elif kind == OTHER:
            label = backend.rsplit('.', 1)[-1]
        return Source(kind, label, True, backend)

    if providers:
        return Source(SSO, f"SSO ({', '.join(providers)})", False)
    if usable_password:
        return Source(LOCAL, 'Local', False)

    ldap = any(backend_kind(b) == LDAP for b in configured_backends)
    if ldap and not header_enabled:
        return Source(LDAP, 'LDAP', False)
    if header_enabled and not ldap:
        return Source(HEADER, 'Remote header', False)
    if ldap and header_enabled:
        return Source(REMOTE, 'LDAP or header', False)
    return Source(REMOTE, 'No password', False)
