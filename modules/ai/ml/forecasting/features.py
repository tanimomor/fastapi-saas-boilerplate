"""Turn sales rows into a daily series, with 0 on days without sales."""

from collections import defaultdict
from collections.abc import Iterable
from datetime import date, timedelta


def daily_series(sales: Iterable[tuple[date, int]], start: date, end: date) -> list[int]:
    by_day: dict[date, int] = defaultdict(int)
    for day, qty in sales:
        by_day[day] += qty
    days = (end - start).days + 1
    return [by_day[start + timedelta(days=i)] for i in range(days)]
