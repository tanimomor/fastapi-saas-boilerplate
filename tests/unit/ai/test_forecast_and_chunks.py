from datetime import date

from modules.ai.ml.forecasting.features import daily_series
from modules.ai.ml.forecasting.predict import forecast
from modules.ai.ml.forecasting.train import fit
from modules.ai.rag.ingest import chunk_text


def test_daily_series_fills_missing_days() -> None:
    sales = [(date(2026, 1, 1), 5), (date(2026, 1, 3), 2), (date(2026, 1, 3), 1)]
    assert daily_series(sales, date(2026, 1, 1), date(2026, 1, 4)) == [5, 0, 3, 0]


def test_forecast_follows_a_steady_series() -> None:
    model = fit([10] * 14)
    assert forecast(model, 3) == [10.0, 10.0, 10.0]


def test_chunks_overlap_and_cover_all_words() -> None:
    text = " ".join(f"w{i}" for i in range(500))
    chunks = chunk_text(text, size=200, overlap=40)
    assert len(chunks) > 1
    assert all(len(c) <= 200 for c in chunks)
    assert chunks[0].split()[-1] in chunks[1].split()  # shared words at the edge
    assert chunks[-1].split()[-1] == "w499"
