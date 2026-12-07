"""
The light variant: only what NetBox already stores, no new model.
- Local Password: the user has a usable password (can sign in with the login form)
- SSO: the social auth providers the user is linked to
"""
from collections import defaultdict

import django_tables2 as tables
from django.contrib.auth.hashers import is_password_usable
from social_django.models import UserSocialAuth

from netbox.tables import columns
from users.tables import TokenTable, UserTable
from utilities.tables import register_table_column


def has_password(encoded):
    """
    A password one can sign in with. Users created by the remote header backend have an empty
    password (''), which Django still calls usable; those of LDAP and SSO an unusable one ('!...').
    """
    return bool(encoded) and is_password_usable(encoded)


def sso_providers(user_ids):
    providers = defaultdict(set)
    for user_id, provider in UserSocialAuth.objects.filter(user_id__in=user_ids).values_list('user_id', 'provider'):
        providers[user_id].add(provider)
    return {pk: sorted(p) for pk, p in providers.items()}


class _UserColumnMixin:
    """The row's user (users) or the token's owner (tokens)."""

    def __init__(self, via_token=False, **kwargs):
        kwargs.setdefault('orderable', False)
        kwargs.setdefault('empty_values', ())
        kwargs.setdefault('accessor', tables.A('pk'))
        super().__init__(**kwargs)
        self.via_token = via_token

    def user(self, record):
        return record.user if self.via_token else record

    def user_id(self, record):
        return record.user_id if self.via_token else record.pk


class LocalPasswordColumn(_UserColumnMixin, columns.BooleanColumn):

    def render(self, record):
        return super().render(has_password(self.user(record).password))

    def value(self, record):
        return str(has_password(self.user(record).password))


class SSOColumn(_UserColumnMixin, tables.Column):

    def _providers(self, record, table):
        # One query per table: the current page, or everything for exports
        cache = getattr(table, '_sso_providers', None)
        if cache is None:
            page = getattr(table, 'page', None)
            rows = page.object_list if page is not None else table.data
            cache = table._sso_providers = sso_providers([self.user_id(getattr(r, 'record', r)) for r in rows])
        return cache.get(self.user_id(record), [])

    def render(self, record, table):
        return ', '.join(self._providers(record, table)) or '—'

    def value(self, record, table):
        return ', '.join(self._providers(record, table))


COLUMNS = ('local_password', 'sso')


def register_columns(default=True):
    register_table_column(LocalPasswordColumn(verbose_name='Local Password'), 'local_password', UserTable)
    register_table_column(SSOColumn(verbose_name='SSO'), 'sso', UserTable)
    register_table_column(LocalPasswordColumn(via_token=True, verbose_name='Owner Local Password'),
                          'local_password', TokenTable)
    register_table_column(SSOColumn(via_token=True, verbose_name='Owner SSO'), 'sso', TokenTable)
    if default:
        for table in (UserTable, TokenTable):
            table.Meta.default_columns = (*table.Meta.default_columns,
                                          *(c for c in COLUMNS if c not in table.Meta.default_columns))
