"""
NetBox fills URL and license of a plugin only from its online catalog, not for local plugins. Add ours to
the plugin page (/core/plugins/netbox_auth_source/) by wrapping get_local_plugins.
"""
import functools

PLUGIN = 'netbox_auth_source'
METADATA = {
    'homepage_url': 'https://github.com/zebbra/netbox-auth-source',
    'license_type': 'MIT',
    'package_name_pypi': 'netbox-auth-source',
}


def _wrap(get_local_plugins):
    @functools.wraps(get_local_plugins)
    def wrapper(*args, **kwargs):
        plugins = get_local_plugins(*args, **kwargs)
        plugin = plugins.get(PLUGIN)
        if plugin is not None:
            for key, value in METADATA.items():
                if not getattr(plugin, key, None):
                    setattr(plugin, key, value)
        return plugins

    wrapper._auth_source_metadata = True
    return wrapper


def register():
    from core import plugins, views

    for module in (plugins, views):
        func = getattr(module, 'get_local_plugins', None)
        if func is not None and not getattr(func, '_auth_source_metadata', False):
            module.get_local_plugins = _wrap(func)
