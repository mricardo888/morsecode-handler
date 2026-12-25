from __future__ import annotations

import io
import types
from collections.abc import MutableMapping
from typing import cast

import pytest

import morsecode_handler
from morsecode_handler import LanguageNotFoundError, get_mapping, supported_languages
from morsecode_handler.__main__ import main


def test_version_and_exports() -> None:
    assert isinstance(morsecode_handler.__version__, str)
    assert morsecode_handler.__version__
    for name in (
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
    ):
        assert name in morsecode_handler.__all__


def test_supported_languages() -> None:
    langs = supported_languages()
    assert isinstance(langs, tuple)
    assert len(langs) == 40
    assert langs == tuple(sorted(langs))
    assert "COMMON" not in langs
    assert "EN" in langs
    assert "KO" in langs


def test_get_mapping_is_immutable() -> None:
    mapping = get_mapping("en")
    assert isinstance(mapping, types.MappingProxyType)
    assert mapping["A"] == ".-"
    assert mapping["."] == ".-.-.-"
    with pytest.raises(TypeError):
        cast(MutableMapping[str, str], mapping)["A"] = "bad"

    with pytest.raises(LanguageNotFoundError):
        get_mapping("ZZ")


def test_docstrings_have_no_noqa() -> None:
    for fn in (
        morsecode_handler.encode,
        morsecode_handler.decode,
        morsecode_handler.supported_languages,
        morsecode_handler.get_mapping,
    ):
        doc = fn.__doc__ or ""
        assert "# noqa" not in doc


def test_cli_encode_decode_and_flags(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["encode", "HELLO WORLD"]) == 0
    assert capsys.readouterr().out.strip() == ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."

    assert main(["decode", ".... . .-.. .-.. --- / .-- --- .-. .-.. -.."]) == 0
    assert capsys.readouterr().out.strip() == "HELLO WORLD"

    assert main(["decode", "... --- ...", "--lang", "DE"]) == 0
    assert capsys.readouterr().out.strip() == "SOS"

    assert main(["decode", ".... . .-.. .-.. ---", "--lowercase"]) == 0
    assert capsys.readouterr().out.strip() == "hello"

    assert main(["decode", ".... . .-.. .-.. ---", "--preserve-case"]) == 0
    assert capsys.readouterr().out.strip() == "hello"

    assert main(["encode", "HELLO 🙂", "--lenient"]) == 0
    assert capsys.readouterr().out.strip() == ".... . .-.. .-.. --- / ?"

    assert main(["encode", "H🙂I", "--lenient", "--unknown", ""]) == 0
    assert capsys.readouterr().out.strip() == ".... .."

    assert main(["encode", "HI YO", "--letter-sep", ",", "--word-sep", "|"]) == 0
    assert capsys.readouterr().out.strip() == "....,..,|,-.--,---"

    assert main(["decode", "-..."]) == 0
    assert capsys.readouterr().out.strip() == "B"

    assert main(["decode", "---"]) == 0
    assert capsys.readouterr().out.strip() == "O"

    assert main(["decode", "--"]) == 0
    assert capsys.readouterr().out.strip() == "M"

    assert main(["decode", "-"]) == 0
    assert capsys.readouterr().out.strip() == "T"

    assert main(["decode", "-...", "--lowercase"]) == 0
    assert capsys.readouterr().out.strip() == "b"

    assert main(["decode", "--", "-..."]) == 0
    assert capsys.readouterr().out.strip() == "B"


def test_cli_list_languages_and_version(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["--list-languages"]) == 0
    out = capsys.readouterr().out.strip().split()
    assert len(out) == 40
    assert "EN" in out

    with pytest.raises(SystemExit) as exc_info:
        main(["--version"])
    assert exc_info.value.code == 0
    assert morsecode_handler.__version__ in capsys.readouterr().out


class _FakeStdin(io.StringIO):
    def __init__(self, value: str, *, is_tty: bool) -> None:
        super().__init__(value)
        self._is_tty = is_tty

    def isatty(self) -> bool:
        return self._is_tty


def test_cli_stdin_and_errors(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    # Explicit '-' reads from stdin.
    monkeypatch.setattr("sys.stdin", _FakeStdin("SOS\n", is_tty=False))
    assert main(["encode", "-"]) == 0
    assert capsys.readouterr().out.strip() == "... --- ..."

    # Non-TTY omitted positional argument reads from stdin.
    monkeypatch.setattr("sys.stdin", _FakeStdin("... --- ...\n", is_tty=False))
    assert main(["decode"]) == 0
    assert capsys.readouterr().out.strip() == "SOS"

    # Interactive TTY omitted positional argument exits with argparse error code 2.
    monkeypatch.setattr("sys.stdin", _FakeStdin("", is_tty=True))
    with pytest.raises(SystemExit) as exc_info:
        main(["encode"])
    assert exc_info.value.code == 2

    # Missing command exits with code 2.
    with pytest.raises(SystemExit) as cmd_exc:
        main([])
    assert cmd_exc.value.code == 2

    # Domain errors and invalid separators return exit code 2 and write to stderr.
    assert main(["encode", "🙂"]) == 2
    assert "Error:" in capsys.readouterr().err

    assert main(["encode", "HI", "--lang", "ZZ"]) == 2
    assert "Error:" in capsys.readouterr().err

    assert main(["encode", "HI", "--letter-sep", ""]) == 2
    assert "Error:" in capsys.readouterr().err
