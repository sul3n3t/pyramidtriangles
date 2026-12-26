import importlib
import pkgutil

import pytest

import pyramidtriangles

MODULES = [module.name for module in pkgutil.walk_packages(pyramidtriangles.__path__, 'pyramidtriangles.')]


@pytest.mark.parametrize('name', MODULES)
def test_module_imports(name):
    """Finds modules that nothing else imports, and that import code which is gone."""
    importlib.import_module(name)
