"""
Command-line interface for the morsecode_handler package.

Examples:
    morsecode-handler encode "HELLO WORLD"
    morsecode-handler decode "... --- ..."
    morsecode-handler encode "Hello 🙂" --lang EN --lenient
    echo "SOS" | morsecode-handler encode
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence

from . import __version__
from .core import DEFAULT_LANG, decode, encode, supported_languages
from .exceptions import MorseCodeError


def _add_common_args(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--lang",
        default=DEFAULT_LANG,
        help=f"Language ISO 639-1 code (default: {DEFAULT_LANG}).",
    )
    p.add_argument(
        "--lenient",
        action="store_true",
        help="Allow unknown chars/tokens instead of raising errors.",
    )
    p.add_argument(
        "--unknown",
        default="?",
        help="Placeholder emitted for unknown chars/tokens in --lenient mode (default: '?').",
    )
    p.add_argument(
        "--word-sep",
        default="/",
        help="Separator between Morse words (default: '/').",
    )
    p.add_argument(
        "--letter-sep",
        default=" ",
        help="Separator between Morse letters (default: ' ').",
    )
    p.add_argument(
        "--lowercase",
        action="store_true",
        help="Output lowercase characters when decoding.",
    )
    p.add_argument(
        "--preserve-case",
        action="store_true",
        help="Deprecated alias for --lowercase when decoding.",
    )


_DECODE_BOOL_FLAGS = frozenset({"-h", "--help", "--lenient", "--lowercase", "--preserve-case"})
_DECODE_VALUE_FLAGS = frozenset({"--lang", "--unknown", "--word-sep", "--letter-sep"})
_MORSE_TOKEN_CHARS = frozenset({".", "-", " ", "\t"})


def _normalize_decode_argv(raw_argv: Sequence[str] | None) -> list[str]:
    """Prevent single leading-dash Morse tokens in `decode` from parsing as CLI flags."""
    args_list = list(sys.argv[1:] if raw_argv is None else raw_argv)

    cmd_idx: int | None = None
    for idx, tok in enumerate(args_list):
        if not tok.startswith("-"):
            cmd_idx = idx
            break

    if cmd_idx is None or args_list[cmd_idx] != "decode":
        return args_list

    i = cmd_idx + 1
    while i < len(args_list):
        tok = args_list[i]
        if tok in _DECODE_BOOL_FLAGS:
            i += 1
            continue
        if tok in _DECODE_VALUE_FLAGS:
            i += 2
            continue
        if "=" in tok and tok.split("=", 1)[0] in _DECODE_VALUE_FLAGS:
            i += 1
            continue
        if tok == "--" and i + 1 < len(args_list):
            next_tok = args_list[i + 1]
            next_flag = next_tok.split("=", 1)[0]
            if next_tok not in _DECODE_BOOL_FLAGS and next_flag not in _DECODE_VALUE_FLAGS:
                return args_list
        if tok.startswith("-") and set(tok) <= _MORSE_TOKEN_CHARS:
            args_list[i] = f" {tok}"
        i += 1

    return args_list


def _resolve_input(
    value: str | None,
    subparser: argparse.ArgumentParser,
    arg_name: str,
    *,
    allow_dash_stdin: bool,
) -> str:
    if value is None:
        if sys.stdin.isatty():
            subparser.error(f"the following arguments are required: {arg_name}")
        return sys.stdin.read()
    if allow_dash_stdin and value == "-" and not sys.stdin.isatty():
        return sys.stdin.read()
    return value


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="morsecode-handler",
        description="Encode and decode Morse code with language support.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--list-languages",
        action="store_true",
        help="List all supported ISO 639-1 language codes and exit.",
    )
    subparsers = parser.add_subparsers(dest="command", required=False)

    enc = subparsers.add_parser("encode", help="Encode plain text to Morse code")
    enc.add_argument(
        "text",
        nargs="?",
        default=None,
        help="The text to encode (reads from stdin if '-' or piped).",
    )
    _add_common_args(enc)

    dec = subparsers.add_parser("decode", help="Decode Morse code to plain text")
    dec.add_argument(
        "morse",
        nargs="?",
        default=None,
        help="The Morse code string to decode (reads from stdin if piped).",
    )
    _add_common_args(dec)

    args = parser.parse_args(_normalize_decode_argv(argv))

    if args.list_languages:
        print(" ".join(supported_languages()))
        return 0

    if args.command is None:
        parser.error("the following arguments are required: command")

    try:
        if args.command == "encode":
            payload = _resolve_input(args.text, enc, "text", allow_dash_stdin=True)
            result = encode(
                payload,
                language=args.lang,
                strict=not args.lenient,
                unknown=args.unknown,
                letter_sep=args.letter_sep,
                word_sep=args.word_sep,
            )
        else:
            payload = _resolve_input(args.morse, dec, "morse", allow_dash_stdin=False)
            result = decode(
                payload,
                language=args.lang,
                strict=not args.lenient,
                unknown=args.unknown,
                uppercase=not (args.lowercase or args.preserve_case),
                letter_sep=args.letter_sep,
                word_sep=args.word_sep,
            )

        print(result)
        return 0

    except (MorseCodeError, ValueError) as e:
        print(f"Error: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
