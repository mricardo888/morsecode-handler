"""
Custom exception types for the morsecode_handler package.
"""

from __future__ import annotations

from collections.abc import Sequence


class MorseCodeError(Exception):
    """Base class for all morsecode_handler errors."""


class LanguageNotFoundError(MorseCodeError):
    """Raised when a requested language dictionary is not available."""

    def __init__(self, language: str, available: Sequence[str] | None = None) -> None:
        self.language = language
        self.available: list[str] = list(available) if available else []
        available_str = ", ".join(self.available) or "None"
        super().__init__(f"Language '{language}' not found. Available: {available_str}.")


class UnknownCharacterError(MorseCodeError):
    """Raised when encoding encounters a character not present in the selected language."""

    def __init__(self, char: str, position: int, language: str) -> None:
        self.char = char
        self.position = position
        self.language = language
        super().__init__(
            f"Unknown character {char!r} at position {position} for language '{language}'."
        )


class UnknownMorseCodeError(MorseCodeError):
    """Raised when decoding encounters a token not present in the selected language."""

    def __init__(self, token: str, index: int, language: str) -> None:
        self.token = token
        self.index = index
        self.language = language
        super().__init__(
            f"Unknown Morse token {token!r} at index {index} for language '{language}'."
        )
