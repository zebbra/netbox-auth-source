# netbox-auth-source (light)

NetBox plugin that shows which users can sign in with a password stored in NetBox and which are
linked to SSO. This is the light variant: it only reads what NetBox already stores, no new model, no
migration. The full plugin (branch `main`) also records the backend of every login.

## Why

NetBox does not show how a user signs in. Most instances have SSO (OIDC directly, or a proxy that
passes the user in a header) and, next to it, a few local accounts: break-glass admins, service
accounts for API tokens.

From the UI, nobody can tell which accounts can still sign in with a local password. We are blind to
whether there is a way around SSO: a local account an admin created with a weak password, an SSO
user someone gave a password, or a "system" user created for a token that nobody remembers. An audit
today means reading the database.

## What it shows

- **Columns *Local Password* and *SSO*** on `/users/users/`, and *Owner Local Password* and *Owner SSO*
  on `/users/tokens/` (the token's owner). Shown by default, also in the CSV export.
- **Panel *Authentication*** on the user and the token detail page: local password, SSO links
  (provider and uid).

*Local password* is a password one can sign in with. Users created by LDAP or SSO have an unusable
password (`!…`), users created by the remote header backend an empty one; neither counts.

## Installation and configuration

NetBox 4.6.5+.

```
pip install git+https://github.com/zebbra/netbox-auth-source@light
```

```python
PLUGINS = ["netbox_auth_source"]
PLUGINS_CONFIG = {
    "netbox_auth_source": {
        "default_column": True,  # False: users add the columns via "Configure Table"
    },
}
```

## Development

```
cd dev
docker compose up -d     # http://localhost:8016, admin / admin; seeds alice … frank with tokens
docker compose run --rm seed
docker compose exec netbox sh -c "/opt/netbox/venv/bin/python /opt/netbox/netbox/manage.py shell < /demo/smoke.py"
```
