"""Importing the package registers every built-in adapter. A new tool is added
by creating its module here and importing it below — nothing else changes."""
from . import galah, nissayon, shomer  # noqa: F401  (imported for their register() side effect)
from .base import get, names, register  # noqa: F401
