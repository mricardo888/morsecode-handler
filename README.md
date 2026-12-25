# 📡 Morsecode Handler

Easily **encode and decode Morse code** in Python 🐍.  
This library is lightweight, zero-dependency, typed (`py.typed`), and includes both a **Python API** and a **Command-Line Interface (CLI)**.

✅ Learn Morse code  
✅ Encode secret messages  
✅ Use it in scripts, projects, or just for fun

---

## 🚀 Installation

Install from [PyPI](https://pypi.org/project/morsecode-handler/):

```bash
pip install morsecode-handler
```

Requires **Python 3.10+**.

---

## 🛠️ Usage in Python

```python
import morsecode_handler

# Encode text (supports letters, digits, and all 18 ITU-R M.1677-1 punctuation marks)
encoded = morsecode_handler.encode("Hello, world!")
print(encoded)
# .... . .-.. .-.. --- --..-- / .-- --- .-. .-.. -.. -.-.--

# Decode Morse back to text
decoded = morsecode_handler.decode(".... . .-.. .-.. --- / .-- --- .-. .-.. -..")
print(decoded)
# HELLO WORLD

# Decode to lowercase
morsecode_handler.decode(".... . .-.. .-.. ---", uppercase=False)
# 'hello'
```

### Lenient Mode (replace or skip unknown characters)

```python
import morsecode_handler

morsecode_handler.encode("HELLO 🙂", strict=False, unknown="?")
# '.... . .-.. .-.. --- / ?'

# Skip unknown characters cleanly
morsecode_handler.encode("HELLO 🙂 WORLD", strict=False, unknown="")
# '.... . .-.. .-.. --- / .-- --- .-. .-.. -..'
```

### Custom Separators

```python
import morsecode_handler

morsecode_handler.encode("HI YO", word_sep="   ")
# '.... ..   -.-- ---'

morsecode_handler.decode("....,..,|,-.--,---", letter_sep=",", word_sep="|")
# 'HI YO'
```

### Language Introspection

```python
import morsecode_handler

langs = morsecode_handler.supported_languages()  # sorted tuple of 40 ISO 639-1 codes
mapping = morsecode_handler.get_mapping("DE")  # immutable MappingProxyType
```

---

## 💻 Command Line Tool

Once installed, you get the `morsecode-handler` CLI (the `morsecode_handler` alias is also installed):

```bash
# Encode
morsecode-handler encode "HELLO WORLD"
# .... . .-.. .-.. --- / .-- --- .-. .-.. -..

# Decode (with optional lowercase output)
morsecode-handler decode ".... . .-.. .-.. --- / .-- --- .-. .-.. -.." --lowercase
# hello world

# Lenient mode (replace or skip unknown characters)
morsecode-handler encode "HELLO 🙂" --lenient --unknown "?"
# .... . .-.. .-.. --- / ?

# Pipe from stdin (or pass '-' as the argument)
echo "SOS" | morsecode-handler encode
# ... --- ...

# List supported languages and check version
morsecode-handler --list-languages
morsecode-handler --version
```

---

## 🌍 Supported Languages

This library supports **40 languages** across Latin, Cyrillic, Arabic, Hebrew, Greek, and Korean (SKATS with Hangul syllable decomposition) scripts.  
Language codes follow the **ISO 639-1 standard** (e.g., `EN` for English, `FR` for French, `RU` for Russian).

| Code | Language     | Code | Language    | Code | Language    | Code | Language   |
|------|--------------|------|-------------|------|-------------|------|------------|
| AF   | Afrikaans    | AR   | Arabic      | EU   | Basque      | CA   | Catalan    |
| HR   | Croatian     | CS   | Czech       | DA   | Danish      | NL   | Dutch      |
| EN   | English      | EO   | Esperanto   | ET   | Estonian    | FI   | Finnish    |
| FR   | French       | GL   | Galician    | DE   | German      | EL   | Greek      |
| HE   | Hebrew       | HU   | Hungarian   | IS   | Icelandic   | ID   | Indonesian |
| GA   | Irish        | IT   | Italian     | KO   | Korean      | LV   | Latvian    |
| LT   | Lithuanian   | MS   | Malay       | NO   | Norwegian   | PL   | Polish     |
| PT   | Portuguese   | RO   | Romanian    | RU   | Russian     | SR   | Serbian    |
| SK   | Slovak       | SL   | Slovenian   | ES   | Spanish     | SV   | Swedish    |
| TL   | Tagalog      | TR   | Turkish     | UK   | Ukrainian   | VI   | Vietnamese |

---

## ⚡ Features

* 🔑 Encode and decode Morse code with full ITU-R M.1677-1 punctuation support
* 🎯 Strict mode (raise typed exceptions) or Lenient mode (replace or skip unknowns)
* 🔤 Lowercase decoding (`uppercase=False`) and customizable `letter_sep` / `word_sep`
* 💻 CLI with stdin piping, `--lowercase`, `--unknown`, `--list-languages`, and `--version`
* 🌍 40 languages via JSON dictionary with Korean Hangul decomposition and SKATS support
* 🔍 Public introspection helpers (`supported_languages()`, `get_mapping()`)
* 🚀 Lazy-loaded data with immutable `@functools.lru_cache`-backed mappings
* 🏷️ PEP 561 `py.typed` marker and strict `mypy` type annotations
* 📝 MIT licensed — free to use anywhere

---

## 🛠️ Development & Testing

We welcome contributions! Clone the repository and install the `dev` dependencies:

```bash
git clone https://github.com/mricardo888/morsecode-handler.git
cd morsecode-handler
pip install -e ".[dev]"
```

Run tests, linting, formatting checks, and strict type-checking:

```bash
pytest -v
ruff check .
ruff format --check .
mypy morsecode_handler tests
```

---

## 📜 License

Released under the MIT [License](LICENSE).  
Created by **Ricardo** ([mricardo888](https://github.com/mricardo888)).
