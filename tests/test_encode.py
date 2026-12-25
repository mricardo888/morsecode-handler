from __future__ import annotations

import pytest

import morsecode_handler
from morsecode_handler import LanguageNotFoundError, UnknownCharacterError, encode


def test_encode_basic_and_case_insensitive() -> None:
    expected = ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."
    assert encode("HELLO WORLD") == expected
    assert encode("Hello World") == expected
    assert encode("hello world") == expected


def test_encode_empty_and_whitespace() -> None:
    assert encode("") == ""
    assert encode("   ") == ""
    assert encode("  \t\n  ") == ""
    assert encode("  HELLO\t\nWORLD  ") == ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."


def test_encode_digits_and_all_itu_punctuation() -> None:
    punct_map = {
        ".": ".-.-.-",
        ",": "--..--",
        "?": "..--..",
        "'": ".----.",
        "!": "-.-.--",
        "/": "-..-.",
        "(": "-.--.",
        ")": "-.--.-",
        "&": ".-...",
        ":": "---...",
        ";": "-.-.-.",
        "=": "-...-",
        "+": ".-.-.",
        "-": "-....-",
        "_": "..--.-",
        '"': ".-..-.",
        "$": "...-..-",
        "@": ".--.-.",
    }
    assert encode("0123456789") == "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----."
    for ch, expected in punct_map.items():
        assert encode(ch) == expected

    assert encode("Hello, world!") == ".... . .-.. .-.. --- --..-- / .-- --- .-. .-.. -.. -.-.--"
    assert encode("user@example.com") == (
        "..- ... . .-. .--.-. . -..- .- -- .--. .-.. . .-.-.- -.-. --- --"
    )
    assert encode("A/B") == ".- -..-. -..."


def test_encode_unknown_character_error_attributes() -> None:
    with pytest.raises(UnknownCharacterError) as exc_info:
        encode("HI 🙂")
    err = exc_info.value
    assert err.char == "🙂"
    assert err.position == 3
    assert err.language == "EN"

    # Error position must remain exact even when 'ß' precedes the unknown char in DE.
    with pytest.raises(UnknownCharacterError) as de_exc:
        encode("Straße 🙂", language="DE")
    de_err = de_exc.value
    assert de_err.char == "🙂"
    assert de_err.position == 7
    assert de_err.language == "DE"


def test_encode_lenient_mode_and_empty_unknown() -> None:
    assert encode("HELLO 🙂", strict=False, unknown="?") == ".... . .-.. .-.. --- / ?"
    assert encode("H🙂E🙂L🙂L🙂O", strict=False, unknown="") == ".... . .-.. .-.. ---"
    assert encode("HELLO 🙂 WORLD", strict=False, unknown="") == (
        ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."
    )


def test_encode_custom_separators_and_validation() -> None:
    assert encode("HI YO", letter_sep=",", word_sep="|") == "....,..,|,-.--,---"
    assert encode("HI YO", word_sep="   ") == ".... ..   -.-- ---"
    assert encode("HI YO", word_sep=" / ") == ".... .. / -.-- ---"

    with pytest.raises(ValueError, match="letter_sep must be non-empty"):
        encode("HI", letter_sep="")
    with pytest.raises(ValueError, match="word_sep must be non-empty"):
        encode("HI", word_sep="")
    with pytest.raises(ValueError, match="must differ"):
        encode("HI", letter_sep="/", word_sep="/")


def test_encode_nfc_normalization_and_language_isolation() -> None:
    assert encode("Cafe\u0301", language="FR") == "-.-. .- ..-. ."
    with pytest.raises(UnknownCharacterError) as exc_info:
        encode("Ñ", language="EN")
    assert exc_info.value.char == "Ñ"
    assert exc_info.value.language == "EN"


def test_encode_invalid_language() -> None:
    with pytest.raises(LanguageNotFoundError) as exc_info:
        encode("HI", language="ZZ")
    assert exc_info.value.language == "ZZ"
    assert "EN" in exc_info.value.available
    assert "COMMON" not in exc_info.value.available


def test_encode_multilingual() -> None:
    # ES, GL, EU, TL share --.-- for Ñ
    for lang in ("ES", "GL", "EU", "TL"):
        assert encode("Ñ", language=lang) == "--.--"

    # DE uses official Eszett code ...--.. and handles both ß and ẞ
    assert encode("Straße", language="DE") == "... - .-. .- ...--.. ."
    assert encode("STRAẞE", language="DE") == "... - .-. .- ...--.. ."
    # In EN (no ẞ override), 'ß' expands to 'SS'
    assert encode("Straße", language="EN") == "... - .-. .- ... ... ."

    # FR, RO, TR
    assert encode("Ça va", language="FR") == "-.-. .- / ...- .-"
    assert encode("ȘȚ", language="RO") == "... -"
    assert encode("İstanbul", language="TR") == ".. ... - .- -. -... ..- .-.."
    assert encode("ışık", language="TR") == ".. ... .. -.-"

    # VI with full precomposed tone marks
    assert encode("Việt Nam", language="VI") == "...- .. . - / -. .- --"
    assert encode("Nguyễn", language="VI") == "-. --. ..- -.-- . -."

    # RU, UK
    assert encode("Привет", language="RU") == ".--. .-. .. .-- . -"
    assert encode("Київ", language="UK") == "-.- .. .--- .--"

    # AR (including variants)
    assert encode("القاهرة", language="AR") == ".- .-.. --.- .- ..-.. .-. ..-.."
    assert encode("أنا", language="AR") == ".- -. .-"

    # HE (official Hebrew Morse + sofit)
    assert encode("שלום", language="HE") == "... .-.. . --"

    # EL (accented and dialytika vowels)
    assert encode("Αθήνα", language="EL") == ".- -.-. .... -. .-"
    assert encode("ΐ", language="EL") == ".."

    # KO (Hangul syllable decomposition + compound Jamo -> SKATS)
    assert encode("안녕하세요", language="KO") == ("-.- . ..-. ..-. ... -.- .--- . --. -.-- -.- -.")
    assert encode("대한민국", language="KO") == "-... --.- .--- . ..-. -- ..- ..-. .-.. .... .-.."
    assert encode("까치", language="KO") == ".-.. .-.. . -.-. ..-"
    assert encode("닭", language="KO") == "-... . ...- .-.."


def test_encode_package_export_and_whitespace_lang() -> None:
    assert morsecode_handler.encode("sos", language=" en ") == "... --- ..."
