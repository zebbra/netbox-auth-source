import pytest

from netbox_auth_source.source import HEADER, LDAP, LOCAL, OTHER, REMOTE, SSO, backend_kind, classify, has_password

LDAP_BACKEND = 'netbox.authentication.LDAPBackend'
OIDC = 'social_core.backends.open_id_connect.OpenIdConnectAuth'
PERM = 'netbox.authentication.ObjectPermissionBackend'
HEADER_BACKEND = 'netbox.authentication.RemoteUserBackend'


@pytest.mark.parametrize('path, kind', [
    (LDAP_BACKEND, LDAP),
    ('django_auth_ldap.backend.LDAPBackend', LDAP),
    (OIDC, SSO),
    ('social_core.backends.azuread_tenant.AzureADTenantOAuth2', SSO),
    (HEADER_BACKEND, HEADER),
    (PERM, LOCAL),
    ('django.contrib.auth.backends.ModelBackend', LOCAL),
    ('acme.auth.TotallyCustom', OTHER),
])
def test_backend_kind(path, kind):
    assert backend_kind(path) == kind


def test_recorded_backend_wins():
    # an LDAP user with a password set by an admin logged in via LDAP
    s = classify(backend=LDAP_BACKEND, usable_password=True)
    assert (s.kind, s.label, s.exact, s.display) == (LDAP, 'LDAP', True, 'LDAP')
    s = classify(backend=PERM, providers=['oidc'])
    assert (s.kind, s.exact) == (LOCAL, True)


def test_recorded_sso_names_provider():
    assert classify(backend=OIDC, providers=['oidc']).label == 'SSO (oidc)'
    assert classify(backend=OIDC).label == 'SSO (OpenIdConnectAuth)'


def test_recorded_other():
    s = classify(backend='acme.auth.TotallyCustom')
    assert (s.kind, s.label) == (OTHER, 'TotallyCustom')


def test_derived_sso():
    s = classify(providers=['oidc', 'azuread-oauth2', 'oidc'], usable_password=False)
    assert (s.kind, s.label, s.exact, s.display) == (SSO, 'SSO (azuread-oauth2, oidc)', False, 'SSO (azuread-oauth2, oidc)?')


def test_derived_local():
    s = classify(usable_password=True, configured_backends=[LDAP_BACKEND, PERM])
    assert (s.kind, s.display) == (LOCAL, 'Local?')


@pytest.mark.parametrize('backends, header, kind, label', [
    ([LDAP_BACKEND, PERM], False, LDAP, 'LDAP'),
    ([HEADER_BACKEND, PERM], True, HEADER, 'Remote header'),
    ([LDAP_BACKEND, PERM], True, REMOTE, 'LDAP or header'),
    ([OIDC, PERM], False, REMOTE, 'No password'),
])
def test_derived_without_password(backends, header, kind, label):
    s = classify(usable_password=False, configured_backends=backends, header_enabled=header)
    assert (s.kind, s.label, s.exact) == (kind, label, False)


@pytest.mark.parametrize('encoded, expected', [
    ('pbkdf2_sha256$870000$salt$hash', True),
    ('', False),  # remote header backend: get_or_create without a password
    ('!abcdef', False),  # set_unusable_password (LDAP, SSO)
    (None, False),
])
def test_has_password(encoded, expected):
    assert has_password(encoded) is expected


def test_derived_empty_password_is_header():
    s = classify(usable_password=False, empty_password=True, configured_backends=[LDAP_BACKEND, PERM])
    assert (s.kind, s.label, s.exact) == (HEADER, 'Remote header', False)


def test_labels_for_recorded_backend():
    labels = {HEADER_BACKEND: 'OIDC'}
    s = classify(backend=HEADER_BACKEND, labels=labels)
    assert (s.kind, s.label, s.exact, s.backend) == (HEADER, 'OIDC', True, HEADER_BACKEND)
    assert classify(backend=PERM, labels=labels).label == 'Local'


def test_labels_for_derived_source():
    labels = {HEADER_BACKEND: 'OIDC'}
    s = classify(usable_password=False, empty_password=True, configured_backends=[HEADER_BACKEND, PERM], labels=labels)
    assert s.display == 'OIDC?'
    s = classify(usable_password=False, configured_backends=[HEADER_BACKEND, PERM], header_enabled=True, labels=labels)
    assert s.display == 'OIDC?'


def test_css_light_when_derived():
    assert classify(backend=LDAP_BACKEND).css == 'text-bg-purple'
    assert classify(usable_password=True).css == 'bg-blue-lt'
    assert classify(usable_password=False).css == 'bg-secondary-lt'  # gray has no light variant
