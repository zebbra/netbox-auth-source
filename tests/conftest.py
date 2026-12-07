"""
source.py is pure Python. A stand-in package lets the tests import it without running
netbox_auth_source/__init__.py, which needs NetBox.
"""
import sys
import types
from pathlib import Path

ROOT = Path(__file__).parent.parent / 'netbox_auth_source'

if 'netbox_auth_source' not in sys.modules:
    _pkg = types.ModuleType('netbox_auth_source')
    _pkg.__path__ = [str(ROOT)]
    sys.modules['netbox_auth_source'] = _pkg
