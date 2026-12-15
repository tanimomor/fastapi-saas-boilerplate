"""Messages by language. Modules add theirs from localizations/*.json in setup()."""

import json
from pathlib import Path

DEFAULT_LANGUAGE = "en"
SUPPORTED = ("en", "bn")

_messages: dict[str, dict[str, str]] = {lang: {} for lang in SUPPORTED}


def load_folder(folder: Path) -> None:
    """Load en.json, bn.json ... from a module's localizations/ folder."""
    for file in folder.glob("*.json"):
        lang = file.stem
        _messages.setdefault(lang, {}).update(json.loads(file.read_text(encoding="utf-8")))


def pick_language(accept_language: str | None) -> str:
    if not accept_language:
        return DEFAULT_LANGUAGE
    for part in accept_language.split(","):
        code = part.split(";")[0].strip().lower()[:2]
        if code in _messages:
            return code
    return DEFAULT_LANGUAGE


def translate(key: str, lang: str = DEFAULT_LANGUAGE, **params: object) -> str:
    text = _messages.get(lang, {}).get(key) or _messages[DEFAULT_LANGUAGE].get(key) or key
    try:
        return text.format(**params)
    except (KeyError, IndexError):
        return text
