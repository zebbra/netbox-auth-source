# netbox-auth-source

NetBox plugin that shows how a user authenticates: local password, LDAP, SSO (OIDC and other
social auth providers) or the remote header. NetBox itself stores no such field.

## What it shows

- **Column *Auth Source*** on `/users/users/` (the user) and `/users/tokens/` (the token's owner),
  shown by default; also in the CSV export of the current view.
- **Panel *Authentication*** on the user and the token detail page: source, last backend with the
  time, SSO links (provider and uid), whether the user has a local password.
- **Panel *API Tokens*** on the user detail page: the user's tokens (expiry, last used) with a link
  to all of them. Only tokens the viewer may see are listed.
- `manage.py auth_sources` lists the users, `manage.py auth_sources --tokens` the tokens.

## How the source is determined

1. **Recorded (exact):** on every interactive login the plugin stores the backend Django logged the
   user in with (`user_logged_in`). API token requests do not log in and change nothing.
   - `netbox.authentication.LDAPBackend` → **LDAP**
   - `social_core.backends.…` → **SSO (provider)**
   - `netbox.authentication.RemoteUserBackend` → **Remote header**
   - `netbox.authentication.ObjectPermissionBackend` → **Local**
2. **Derived** (shown with `?`, e.g. `LDAP?`) for users without a login since the plugin was installed:
   - a social auth link → **SSO (provider)?**
   - a usable password → **Local?**
   - no usable password: **LDAP?** if LDAP is configured, **Remote header?** if `REMOTE_AUTH_ENABLED`,
     **LDAP or header?** if both, otherwise **No password?** (e.g. an account created for tokens only)

A derived source can be wrong, for example an LDAP user an admin gave a password shows `Local?` until
they log in once.

## Installation and configuration

NetBox 4.6.5+. One migration (table `netbox_auth_source_authsource`).

```
pip install git+https://github.com/zebbra/netbox-auth-source
manage.py migrate
```

```python
PLUGINS = ["netbox_auth_source"]
PLUGINS_CONFIG = {
    "netbox_auth_source": {
        "default_column": True,  # False: users add the column via "Configure Table"
    },
}
```

Users with their own column configuration for the table have to add *Auth Source* themselves
(or open the list with `?include_columns=auth_source`).

## Development

```
cd dev
docker compose up -d     # http://localhost:8016, admin / admin; seeds alice … frank with tokens
docker compose run --rm seed
docker compose exec netbox sh -c "/opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py shell < /demo/smoke.py"
uvx pytest tests         # classification, no NetBox needed
```

The dev NetBox has LDAP and OIDC configured (not reachable) so that the derived sources appear. The
seeded users cover every case: `alice` local, `bob` LDAP, `carol` SSO (all derived), `dave` LDAP and
`erin` SSO recorded, `frank` an LDAP-like user who last logged in locally.
