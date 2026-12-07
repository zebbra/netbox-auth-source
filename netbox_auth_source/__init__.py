from netbox.plugins import PluginConfig

__version__ = '0.1.0+light'


class AuthSourceConfig(PluginConfig):
    name = 'netbox_auth_source'
    verbose_name = 'Auth Source (light)'
    description = 'Show whether users have a local password and which SSO providers they are linked to'
    version = __version__
    author = 'Stefan Grosser'
    base_url = 'auth-source'
    min_version = '4.6.5'
    default_settings = {
        # Show the columns on /users/users/ and /users/tokens/ without configuring the table
        'default_column': True,
    }

    def ready(self):
        super().ready()
        from netbox.plugins import get_plugin_config

        from .tables import register_columns

        register_columns(get_plugin_config('netbox_auth_source', 'default_column'))


config = AuthSourceConfig
