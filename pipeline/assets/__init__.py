"""Each module here is one asset recipe: it defines META and build(**params) -> [objects]."""
import importlib
import pkgutil


def names():
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_"))


def get(name):
    return importlib.import_module(f"{__name__}.{name}")
