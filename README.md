# netbox-auth-source

NetBox plugin that shows how a user authenticates: local password, LDAP, SSO (OIDC and other
social auth providers) or the remote header. NetBox itself stores no such field.

## Why

NetBox does not show how a user signs in. Most instances have SSO (OIDC directly, or a proxy that
passes the user in a header) and, next to it, a few local accounts: break-glass admins, service
accounts for API tokens.

From the UI, nobody can tell which accounts can still sign in with a local password. We are blind to
whether there is a way around SSO: a local account an admin created with a weak password, an SSO
user someone gave a password, or a "system" user created for a token that nobody remembers. An audit
today means reading the database.

This plugin shows it on every user and token, and records how each user actually signed in last.
A light variant without the recording (no model, no migration) is on the branch
[`light`](https://github.com/zebbra/netbox-auth-source/tree/light).

## What it shows

- **Columns *Auth Source* and *Local Password*** on `/users/users/`, *Owner Auth Source* and *Owner
  Local Password* on `/users/tokens/`, shown by default; also in the CSV export of the current view.
  A token itself always authenticates against NetBox: the owner's source tells whose access it
  carries, e.g. an SSO user's token keeps working after the user is disabled in the identity
  provider, as long as the NetBox user is active. *Local Password*
  marks the accounts that can sign in around SSO; sort by it to get them on top.
- **Panel *Authentication*** on the user and the token detail page: source, last backend with the
  time, whether the user has a local password, and the SSO accounts (provider and the user's id
  there). SSO accounts exist only when NetBox does the SSO itself (python-social-auth); behind an
  OIDC proxy (remote header) there are none and the row is hidden.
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
2. **Derived** (shown with `?` and a light badge, e.g. `LDAP?`) for users without a login since the plugin was installed:
   - a social auth link → **SSO (provider)?**
   - a password → **Local?**
   - an empty password → **Remote header?** (the remote header backend creates users without one;
     Django still calls an empty password usable, this plugin does not)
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
        # Labels per backend. An OIDC proxy in front of NetBox logs users in through the remote
        # header backend: label it as what it is.
        "backend_labels": {"netbox.authentication.RemoteUserBackend": "OIDC"},
    },
}
```

Users with their own column configuration for the table have to add *Auth Source* themselves
(or open the list with `?include_columns=auth_source`).

## Uninstall

Drop the table before removing the plugin, otherwise it stays behind with a foreign key to the
users and deleting a user fails:

```
manage.py migrate netbox_auth_source zero
```

Then remove it from `PLUGINS` and uninstall the package. The recorded logins are gone after that;
nothing else in NetBox is touched.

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
`erin` SSO recorded, `frank` an LDAP-like user who last logged in locally, `gina` created by the
remote header backend (labelled `OIDC (proxy)` in the dev config).
