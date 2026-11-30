'''
Import smoke tests for the installed package.

These tests exercise the import paths that must work after a wheel install.
They do not touch the network or the filesystem.
'''

import importlib


def test_import_cammcat():
    module = importlib.import_module('cammcat')
    assert module.__name__ == 'cammcat'


def test_import_datatypes_package():
    module = importlib.import_module('cammcat.datatypes')
    assert hasattr(module, '__path__')


def test_import_datatypes_modules():
    cif = importlib.import_module('cammcat.datatypes.cif')
    nexus = importlib.import_module('cammcat.datatypes.nexus')

    assert hasattr(cif, 'get_metadata_from_cif_file')
    assert hasattr(nexus, 'get_metadata_from_nexus_file')


def test_import_cli_entry_point():
    module = importlib.import_module('cammcat.cli')
    assert callable(module.cli)
