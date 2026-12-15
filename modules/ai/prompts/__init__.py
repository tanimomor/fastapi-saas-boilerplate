"""Prompts live in files with a version in the name (order_assistant.v1.md), so a
change is a new file that evals can compare with the old one."""

from functools import cache
from pathlib import Path

FOLDER = Path(__file__).parent


@cache
def load_prompt(name: str, version: int | None = None) -> str:
    if version is not None:
        return (FOLDER / f"{name}.v{version}.md").read_text(encoding="utf-8")
    files = sorted(FOLDER.glob(f"{name}.v*.md"), key=lambda p: int(p.stem.rsplit(".v", 1)[1]))
    if not files:
        raise FileNotFoundError(f"no prompt named {name}")
    return files[-1].read_text(encoding="utf-8")
