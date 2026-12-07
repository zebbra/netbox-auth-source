from netbox.plugins import PluginConfig

__version__ = '0.1.0'


class AuthSourceConfig(PluginConfig):
    name = 'netbox_auth_source'
    verbose_name = 'Auth Source'
    description = 'Show how users authenticate (local, LDAP, SSO, remote header) on users and tokens'
    version = __version__
    author = 'Stefan Grosser'
    base_url = 'auth-source'
    min_version = '4.6.5'
    default_settings = {
        # Show the column on /users/users/ and /users/tokens/ without configuring the table
        'default_column': True,
    }

    def ready(self):
        super().ready()
        from . import signals  # noqa: F401  records the backend on login
        from .tables import register_columns

        register_columns(self.default_column_enabled())

    @staticmethod
    def default_column_enabled():
        from netbox.plugins import get_plugin_config

        return get_plugin_config('netbox_auth_source', 'default_column')


config = AuthSourceConfig
