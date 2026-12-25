from __future__ import annotations

import importlib.metadata

from .core import DEFAULT_LANG, decode, encode, get_mapping, supported_languages
from .exceptions import (
    LanguageNotFoundError,
    MorseCodeError,
    UnknownCharacterError,
    UnknownMorseCodeError,
)

try:
    __version__ = importlib.metadata.version("morsecode-handler")
except importlib.metadata.PackageNotFoundError:
    __version__ = "0.2.0"

__all__ = [
    "__version__",
    "DEFAULT_LANG",
    "encode",
    "decode",
    "supported_languages",
    "get_mapping",
    "MorseCodeError",
    "LanguageNotFoundError",
    "UnknownCharacterError",
    "UnknownMorseCodeError",
]
