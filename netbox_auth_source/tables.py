import django_tables2 as tables
from django.utils.html import format_html

from netbox.tables import columns
from users.tables import TokenTable, UserTable
from utilities.tables import register_table_column

from .lookup import sources_for
from .source import has_password

COLUMN = 'auth_source'
PASSWORD_COLUMN = 'local_password'
DERIVED = 'Derived (no login recorded): from the password and the SSO accounts'


def badge(source):
    if source is None:
        return '—'
    title = source.backend if source.exact else DERIVED
    return format_html('<span class="badge {}" title="{}">{}</span>', source.css, title, source.display)


class AuthSourceColumn(tables.Column):
    """Auth source of the row's user (users) or of the token's owner (tokens)."""

    def __init__(self, via_token=False, **kwargs):
        kwargs.setdefault('verbose_name', 'Auth Source')
        kwargs.setdefault('orderable', False)
        kwargs.setdefault('empty_values', ())
        kwargs.setdefault('accessor', tables.A('pk'))
        super().__init__(**kwargs)
        self.via_token = via_token

    def _user_id(self, record):
        return record.user_id if self.via_token else record.pk

    def _sources(self, table):
        # One lookup per table: the current page, or everything for exports
        cache = getattr(table, '_auth_sources', None)
        if cache is None:
            page = getattr(table, 'page', None)
            rows = page.object_list if page is not None else table.data
            ids = [self._user_id(getattr(row, 'record', row)) for row in rows]
            cache = table._auth_sources = sources_for(ids)
        return cache

    def _source(self, record, table):
        user_id = self._user_id(record)
        sources = self._sources(table)
        if user_id not in sources:  # row outside the cached page
            sources.update(sources_for([user_id]))
        return sources.get(user_id)

    def render(self, record, table):
        return badge(self._source(record, table))

    def value(self, record, table):
        source = self._source(record, table)
        return source.display if source else ''


class LocalPasswordColumn(columns.BooleanColumn):
    """Whether the row's user (or the token's owner) can sign in with a password stored in NetBox."""

    def __init__(self, via_token=False, **kwargs):
        kwargs.setdefault('verbose_name', 'Local Password')
        kwargs.setdefault('orderable', False)
        kwargs.setdefault('empty_values', ())
        kwargs.setdefault('accessor', tables.A('pk'))
        super().__init__(**kwargs)
        self.via_token = via_token

    def _has_password(self, record):
        return has_password((record.user if self.via_token else record).password)

    def render(self, record):
        return super().render(self._has_password(record))

    def value(self, record):
        return str(self._has_password(record))


def register_columns(default=True):
    register_table_column(AuthSourceColumn(), COLUMN, UserTable)
    register_table_column(AuthSourceColumn(via_token=True, verbose_name='Owner Auth Source'), COLUMN, TokenTable)
    register_table_column(LocalPasswordColumn(), PASSWORD_COLUMN, UserTable)
    register_table_column(LocalPasswordColumn(via_token=True, verbose_name='Owner Local Password'),
                          PASSWORD_COLUMN, TokenTable)
    if default:
        for table in (UserTable, TokenTable):
            defaults = tuple(table.Meta.default_columns)
            table.Meta.default_columns = (*defaults, *(c for c in (COLUMN, PASSWORD_COLUMN) if c not in defaults))
