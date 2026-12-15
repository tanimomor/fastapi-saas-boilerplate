"""Score an assistant on fixed questions, so a new prompt or model can be
compared with the old one before it goes live.

Each line of a dataset: {"question": "...", "must_contain": ["...", "..."]}
"""

import json
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

DATASETS = Path(__file__).parent / "datasets"


@dataclass(frozen=True)
class EvalResult:
    total: int
    passed: int
    failures: list[str]

    @property
    def score(self) -> float:
        return self.passed / self.total if self.total else 0.0


def load_dataset(name: str) -> list[dict[str, object]]:
    lines = (DATASETS / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


async def run_eval(
    cases: list[dict[str, object]], answer: Callable[[str], Awaitable[str]]
) -> EvalResult:
    failures: list[str] = []
    for case in cases:
        question = str(case["question"])
        text = (await answer(question)).lower()
        expected = [str(x).lower() for x in case.get("must_contain", [])]  # type: ignore[attr-defined]
        if not all(x in text for x in expected):
            failures.append(question)
    return EvalResult(total=len(cases), passed=len(cases) - len(failures), failures=failures)
