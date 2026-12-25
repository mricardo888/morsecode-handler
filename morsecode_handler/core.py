"""
Core encode/decode functions for the morsecode_handler package.

Public functions:
- encode(text, language="EN", *, strict=True, unknown="?", uppercase=None,
         letter_sep=" ", word_sep="/")
- decode(morse, language="EN", *, strict=True, unknown="?", uppercase=None,
         letter_sep=" ", word_sep="/")
- supported_languages()
- get_mapping(language="EN")

Language keys follow ISO 639-1 two-letter codes (e.g., 'EN').
Shared digits, punctuation, and word space live in the COMMON section.
"""

from __future__ import annotations

import functools
import importlib.resources
import json
import types
import unicodedata
from collections.abc import Mapping
from typing import cast

from .exceptions import (
    LanguageNotFoundError,
    UnknownCharacterError,
    UnknownMorseCodeError,
)

DEFAULT_LANG = "EN"
_COMMON_KEY = "COMMON"

_RAW: dict[str, dict[str, str]] | None = None

_SPECIAL_UPPER: dict[str, str] = {
    "ß": "ẞ",
    "ΐ": "Ϊ",
    "ΰ": "Ϋ",
}

_CHOSEONG = (
    "ㄱ",
    "ㄲ",
    "ㄴ",
    "ㄷ",
    "ㄸ",
    "ㄹ",
    "ㅁ",
    "ㅂ",
    "ㅃ",
    "ㅅ",
    "ㅆ",
    "ㅇ",
    "ㅈ",
    "ㅉ",
    "ㅊ",
    "ㅋ",
    "ㅌ",
    "ㅍ",
    "ㅎ",
)
_JUNGSEONG = (
    "ㅏ",
    "ㅐ",
    "ㅑ",
    "ㅒ",
    "ㅓ",
    "ㅔ",
    "ㅕ",
    "ㅖ",
    "ㅗ",
    "ㅘ",
    "ㅙ",
    "ㅚ",
    "ㅛ",
    "ㅜ",
    "ㅝ",
    "ㅞ",
    "ㅟ",
    "ㅠ",
    "ㅡ",
    "ㅢ",
    "ㅣ",
)
_JONGSEONG = (
    "",
    "ㄱ",
    "ㄲ",
    "ㄳ",
    "ㄴ",
    "ㄵ",
    "ㄶ",
    "ㄷ",
    "ㄹ",
    "ㄺ",
    "ㄻ",
    "ㄼ",
    "ㄽ",
    "ㄾ",
    "ㄿ",
    "ㅀ",
    "ㅁ",
    "ㅂ",
    "ㅄ",
    "ㅅ",
    "ㅆ",
    "ㅇ",
    "ㅈ",
    "ㅊ",
    "ㅋ",
    "ㅌ",
    "ㅍ",
    "ㅎ",
)
_COMPOUND_JAMO: dict[str, str] = {
    "ㄲ": "ㄱㄱ",
    "ㄸ": "ㄷㄷ",
    "ㅃ": "ㅂㅂ",
    "ㅆ": "ㅅㅅ",
    "ㅉ": "ㅈㅈ",
    "ㄳ": "ㄱㅅ",
    "ㄵ": "ㄴㅈ",
    "ㄶ": "ㄴㅎ",
    "ㄺ": "ㄹㄱ",
    "ㄻ": "ㄹㅁ",
    "ㄼ": "ㄹㅂ",
    "ㄽ": "ㄹㅅ",
    "ㄾ": "ㄹㅌ",
    "ㄿ": "ㄹㅍ",
    "ㅀ": "ㄹㅎ",
    "ㅄ": "ㅂㅅ",
    "ㅒ": "ㅑㅣ",
    "ㅖ": "ㅕㅣ",
    "ㅘ": "ㅗㅏ",
    "ㅙ": "ㅗㅐ",
    "ㅚ": "ㅗㅣ",
    "ㅝ": "ㅜㅓ",
    "ㅞ": "ㅜㅔ",
    "ㅟ": "ㅜㅣ",
    "ㅢ": "ㅡㅣ",
}


def _load_data() -> dict[str, dict[str, str]]:
    """Lazy-load the Morse mapping JSON data."""
    global _RAW
    if _RAW is not None:
        return _RAW

    try:
        data_str = (
            importlib.resources.files("morsecode_handler")
            .joinpath("data/morsecode_handler.json")
            .read_text(encoding="utf-8")
        )
        parsed = json.loads(data_str)
    except Exception as e:
        raise RuntimeError(f"Failed to load morsecode_handler.json: {e}") from e

    if not isinstance(parsed, dict):
        raise RuntimeError("morsecode_handler.json must contain a top-level object.")

    raw = cast(dict[str, dict[str, str]], parsed)

    if DEFAULT_LANG not in raw:
        raise RuntimeError(f"morsecode_handler.json must contain an '{DEFAULT_LANG}' base mapping.")
    if _COMMON_KEY not in raw:
        raise RuntimeError(
            f"morsecode_handler.json must contain a '{_COMMON_KEY}' mapping for digits/space."
        )

    _RAW = raw
    return _RAW


def _normalize_lang(lang: str) -> str:
    """Normalize a language ID to stripped uppercase form (e.g., ' en ' -> 'EN')."""
    return lang.strip().upper()


def supported_languages() -> tuple[str, ...]:
    """Return a sorted tuple of all supported ISO 639-1 language codes."""
    raw_data = _load_data()
    return tuple(sorted(k for k in raw_data if k != _COMMON_KEY))


def _get_language_overrides(lang_norm: str) -> dict[str, str]:
    """Return the override dict for a normalized language code.

    Raises:
        LanguageNotFoundError: If the language code is not available.
    """
    raw_data = _load_data()
    if lang_norm == DEFAULT_LANG:
        return {}
    if lang_norm == _COMMON_KEY or lang_norm not in raw_data:
        raise LanguageNotFoundError(lang_norm, available=supported_languages())
    return raw_data[lang_norm]


def _single_char_upper(ch: str) -> str:
    """Uppercase a character only when the result remains a single code point."""
    upper = ch.upper()
    return upper if len(upper) == 1 else ch


@functools.lru_cache(maxsize=64)
def _merge_language_dict_cached(lang_norm: str) -> Mapping[str, str]:
    """Merge EN base letters, language overrides, and COMMON entries into an immutable map."""
    raw_data = _load_data()
    base = raw_data[DEFAULT_LANG]
    overrides = _get_language_overrides(lang_norm)
    common = raw_data[_COMMON_KEY]

    merged: dict[str, str] = {}
    for section in (base, overrides, common):
        for k, v in section.items():
            merged[_single_char_upper(k)] = v

    return types.MappingProxyType(merged)


def get_mapping(language: str = DEFAULT_LANG) -> Mapping[str, str]:
    """Return an immutable character-to-Morse mapping for the given language.

    Raises:
        LanguageNotFoundError: If the language code is not available.
    """
    return _merge_language_dict_cached(_normalize_lang(language))


def _build_reverse_pref_internal(
    merged: Mapping[str, str],
    overrides: Mapping[str, str],
) -> Mapping[str, str]:
    """Build an immutable reverse map (morse -> char) with script-aware preference order.

    Non-Latin script languages (e.g., RU, UK, AR, HE, EL, KO) prefer their script
    override characters before ASCII A-Z so collisions resolve within the script.
    Latin-script languages (including DE with 'ẞ' and RO with 'Ș'/'Ț') prefer ASCII A-Z.
    """
    raw_data = _load_data()
    rev: dict[str, str] = {}

    non_latin_script = bool(overrides) and any(
        not unicodedata.name(k, "LATIN").startswith("LATIN") for k in overrides
    )

    def insert_chars(chars: list[str]) -> None:
        for ch in chars:
            if ch == " ":
                continue
            key = _single_char_upper(ch)
            morse = merged.get(key)
            if morse:
                rev.setdefault(morse, key)

    ascii_az = [chr(cp) for cp in range(ord("A"), ord("Z") + 1)]
    lang_overrides = list(overrides.keys())
    common_keys = list(raw_data[_COMMON_KEY].keys())

    if non_latin_script:
        insert_chars(lang_overrides)
        insert_chars(ascii_az)
    else:
        insert_chars(ascii_az)
        insert_chars(lang_overrides)

    insert_chars(common_keys)

    for ch, morse in merged.items():
        if ch != " " and morse not in rev:
            rev[morse] = ch

    return types.MappingProxyType(rev)


@functools.lru_cache(maxsize=64)
def _build_reverse_pref_cached(lang_norm: str) -> Mapping[str, str]:
    """Cached builder for the reverse Morse-to-character map."""
    merged = _merge_language_dict_cached(lang_norm)
    overrides = _get_language_overrides(lang_norm)
    return _build_reverse_pref_internal(merged, overrides)


def _decompose_hangul_char(ch: str) -> str:
    """Decompose a precomposed Hangul syllable or compound Jamo into SKATS Jamo."""
    cp = ord(ch)
    if 0xAC00 <= cp <= 0xD7A3:
        offset = cp - 0xAC00
        cho = _CHOSEONG[offset // 588]
        jung = _JUNGSEONG[(offset % 588) // 28]
        jong = _JONGSEONG[offset % 28]
        parts = cho + jung + jong
    else:
        parts = ch
    return "".join(_COMPOUND_JAMO.get(c, c) for c in parts)


def _validate_separators(letter_sep: str, word_sep: str) -> None:
    """Validate letter and word separators."""
    if not letter_sep:
        raise ValueError("letter_sep must be non-empty.")
    if not word_sep:
        raise ValueError("word_sep must be non-empty.")
    if letter_sep == word_sep:
        raise ValueError("letter_sep and word_sep must differ.")


def encode(
    text: str,
    language: str = DEFAULT_LANG,
    *,
    strict: bool = True,
    unknown: str = "?",
    uppercase: bool | None = None,
    letter_sep: str = " ",
    word_sep: str = "/",
) -> str:
    """Encode plain text into Morse code.

    Args:
        text: Input text to encode.
        language: Two-letter ISO 639-1 language code (default: 'EN').
        strict: If True, raise UnknownCharacterError for unmapped characters.
            If False, emit ``unknown`` for unmapped characters (empty string skips them).
        unknown: Placeholder used when ``strict=False`` and a character is unmapped.
        uppercase: Retained for backward compatibility; encoding matches characters
            case-insensitively without shifting reported character positions.
        letter_sep: Separator placed between Morse letters (default: ' ').
        word_sep: Separator placed between Morse words (default: '/').

    Returns:
        Encoded Morse string with words separated by ``word_sep`` and letters by ``letter_sep``.

    Raises:
        LanguageNotFoundError: If ``language`` is not supported.
        UnknownCharacterError: If ``strict=True`` and an unmapped character is encountered.
        ValueError: If separators are empty or identical.
    """
    _ = uppercase
    _validate_separators(letter_sep, word_sep)

    lang_norm = _normalize_lang(language)
    mapping = _merge_language_dict_cached(lang_norm)

    if not unicodedata.is_normalized("NFC", text):
        text = unicodedata.normalize("NFC", text)

    words: list[list[str]] = []
    current_word: list[str] = []

    for i, ch in enumerate(text):
        if ch.isspace():
            if current_word:
                words.append(current_word)
                current_word = []
            continue

        code = mapping.get(ch)
        if code is None and ch in _SPECIAL_UPPER:
            code = mapping.get(_SPECIAL_UPPER[ch])
        if code is None:
            upper_ch = ch.upper()
            if len(upper_ch) == 1:
                code = mapping.get(upper_ch)

        if code is not None:
            current_word.append(code)
            continue

        if lang_norm == "KO":
            jamos = _decompose_hangul_char(ch)
            if jamos != ch and all(j in mapping for j in jamos):
                for j in jamos:
                    current_word.append(mapping[j])
                continue

        upper_ch = ch.upper()
        if len(upper_ch) > 1 and all(c in mapping for c in upper_ch):
            for c in upper_ch:
                current_word.append(mapping[c])
            continue

        if strict:
            raise UnknownCharacterError(ch, i, lang_norm)
        if unknown != "":
            current_word.append(unknown)

    if current_word:
        words.append(current_word)

    if not words:
        return ""

    encoded_words = [letter_sep.join(w) for w in words]
    if word_sep.strip() == "" or word_sep.startswith(letter_sep) or word_sep.endswith(letter_sep):
        joiner = word_sep
    else:
        joiner = f"{letter_sep}{word_sep}{letter_sep}"

    return joiner.join(encoded_words)


def decode(
    morse: str,
    language: str = DEFAULT_LANG,
    *,
    strict: bool = True,
    unknown: str = "?",
    uppercase: bool | None = None,
    letter_sep: str = " ",
    word_sep: str = "/",
) -> str:
    """Decode Morse code into plain text.

    Args:
        morse: Morse string with letters separated by ``letter_sep`` and words by ``word_sep``.
        language: Two-letter ISO 639-1 language code (default: 'EN').
        strict: If True, raise UnknownMorseCodeError for unmapped tokens.
            If False, insert ``unknown`` for unmapped tokens (empty string skips them).
        unknown: Placeholder used when ``strict=False`` and a token is unmapped.
        uppercase: If False, lowercase decoded characters (leaving ``unknown`` untouched).
            If True or None, return uppercase characters.
        letter_sep: Separator expected between Morse letters (default: ' ').
        word_sep: Separator expected between Morse words (default: '/').

    Returns:
        Decoded plain text with words separated by single spaces.

    Raises:
        LanguageNotFoundError: If ``language`` is not supported.
        UnknownMorseCodeError: If ``strict=True`` and an unmapped token is encountered.
        ValueError: If separators are empty or identical.
    """
    _validate_separators(letter_sep, word_sep)

    lang_norm = _normalize_lang(language)
    reverse = _build_reverse_pref_cached(lang_norm)
    effective_uppercase = True if uppercase is None else uppercase

    if not morse or not morse.strip():
        return ""

    word_sep_is_blank = word_sep.strip() == ""
    raw_word_sep = word_sep if word_sep_is_blank else word_sep.strip()
    raw_chunks = morse.split(raw_word_sep)

    decoded_words: list[str] = []
    token_idx = 0

    for chunk_i, chunk in enumerate(raw_chunks):
        if chunk_i > 0 and not word_sep_is_blank:
            token_idx += 1

        if letter_sep == " ":
            tokens = chunk.split()
        elif letter_sep.strip() == "":
            tokens = [t for t in chunk.split(letter_sep) if t != ""]
        else:
            tokens = [t.strip() for t in chunk.split(letter_sep) if t.strip()]

        chars: list[str] = []
        for tok in tokens:
            ch = reverse.get(tok)
            if ch is None:
                if strict:
                    raise UnknownMorseCodeError(tok, token_idx, lang_norm)
                if unknown != "":
                    chars.append(unknown)
            else:
                chars.append(ch if effective_uppercase else ch.lower())
            token_idx += 1

        if chars:
            decoded_words.append("".join(chars))

    return " ".join(decoded_words)
