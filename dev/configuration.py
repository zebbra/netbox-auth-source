PLUGINS = ["netbox_auth_source"]

PLUGINS_CONFIG = {
    "netbox_auth_source": {
        "default_column": True,
        # as at BIT: an OIDC proxy in front of NetBox passes the user in a header
        "backend_labels": {"netbox.authentication.RemoteUserBackend": "OIDC (proxy)"},
    },
}

# LDAP and OIDC configured (not reachable here) so that the derived sources are "LDAP?" and "SSO?".
# Local logins still work through ObjectPermissionBackend, which NetBox appends.
REMOTE_AUTH_BACKEND = [
    "netbox.authentication.LDAPBackend",
    "social_core.backends.open_id_connect.OpenIdConnectAuth",
]
SOCIAL_AUTH_OIDC_OIDC_ENDPOINT = "https://sso.example.com/realms/demo"
SOCIAL_AUTH_OIDC_KEY = "netbox"
SOCIAL_AUTH_OIDC_SECRET = "demo"
