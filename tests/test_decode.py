from __future__ import annotations

import pytest

from morsecode_handler import (
    LanguageNotFoundError,
    UnknownMorseCodeError,
    decode,
    encode,
)


def test_decode_basic_and_uppercase_options() -> None:
    morse = ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."
    assert decode(morse) == "HELLO WORLD"
    assert decode(morse, uppercase=None) == "HELLO WORLD"
    assert decode(morse, uppercase=True) == "HELLO WORLD"
    assert decode(morse, uppercase=False) == "hello world"

    # Unknown placeholder case must remain untouched when uppercase=False.
    assert decode(".... xyz .", strict=False, unknown="X", uppercase=False) == "hXe"


def test_decode_empty_and_invalid_language() -> None:
    assert decode("") == ""
    assert decode("   \t\n  ") == ""
    with pytest.raises(LanguageNotFoundError):
        decode("", language="ZZ")


def test_decode_de_and_ro_script_regression() -> None:
    assert decode("... --- ...", language="DE") == "SOS"
    assert decode(".... . .-.. .-.. ---", language="DE") == "HELLO"
    assert decode("... - .-. .- ...--.. .", language="DE") == "STRAẞE"
    assert decode("... --- ...", language="RO") == "SOS"


def test_decode_non_latin_scripts() -> None:
    assert decode("... --- ...", language="RU") == "СОС"
    assert decode("... --- ...", language="UK") == "СОС"
    assert decode("... --- ...", language="EL") == "ΣΟΣ"

    # HE must decode strictly within Hebrew (no Latin 'O' leak).
    he_sos = decode("... --- ...", language="HE")
    assert he_sos == "שהש"
    assert "O" not in he_sos

    assert decode(".- .-.. --.- .- ..-.. .-. ..-..", language="AR") == "القاهره"

    # KO must decode strictly to Hangul Jamo (no Latin 'E' leak).
    ko_hello = decode(".... . .-.. .-.. ---", language="KO")
    assert ko_hello == "ㅜㅏㄱㄱㅍ"
    assert "E" not in ko_hello


def test_round_trip_ascii_digits_and_itu_punctuation() -> None:
    alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    digits = "0123456789"
    punctuation = ".,?'!/()&:;=+-_\"$@"
    sample = f"{alphabet} {digits} {punctuation}"
    assert decode(encode(sample)) == sample


def test_decode_slash_variants_and_custom_separators() -> None:
    assert decode("/ .... . .-.. .-.. --- / / .-- --- .-. .-.. -.. /") == "HELLO WORLD"
    assert decode("..../---") == "H O"
    assert decode(".... ..   -.-- ---", word_sep="   ") == "HI YO"
    assert decode("....,..,|,-.--,---", letter_sep=",", word_sep="|") == "HI YO"
    assert decode("....,.|-.--,---", letter_sep=",", word_sep="|") == "HE YO"

    with pytest.raises(ValueError, match="letter_sep must be non-empty"):
        decode("....", letter_sep="")
    with pytest.raises(ValueError, match="word_sep must be non-empty"):
        decode("....", word_sep="")
    with pytest.raises(ValueError, match="must differ"):
        decode("....", letter_sep=" ", word_sep=" ")


def test_decode_unknown_error_attributes_and_lenient() -> None:
    with pytest.raises(UnknownMorseCodeError) as exc_info:
        decode(".... xyz / ---")
    err = exc_info.value
    assert err.token == "xyz"
    assert err.index == 1
    assert err.language == "EN"

    # Index counts word separator tokens across chunks.
    with pytest.raises(UnknownMorseCodeError) as exc_after_slash:
        decode(".... / xyz")
    assert exc_after_slash.value.index == 2

    assert decode(".... xyz ---", strict=False, unknown="?") == "H?O"
    assert decode(".... xyz ---", strict=False, unknown="") == "HO"
