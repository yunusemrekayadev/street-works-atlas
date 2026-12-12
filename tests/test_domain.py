from datetime import UTC, date, datetime

import pytest
from pydantic import ValidationError

from atlas.domain import AtlasQuery


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("2026-12-20", "2026-12-14"),
        ("2026-12-01", "2027-01-01"),
        ("2026-02-30", "2026-03-01"),
        ("9999-12-31", "9999-12-31"),
    ],
)
def test_window_rejects_invalid_dates(start, end):
    with pytest.raises(ValidationError):
        AtlasQuery(start=start, end=end)


def test_inclusive_calendar_dates_become_a_half_open_istanbul_window():
    start, end = AtlasQuery(start=date(2026, 12, 16), end=date(2026, 12, 16)).window
    assert start.astimezone(UTC) == datetime(2026, 12, 15, 21, tzinfo=UTC)
    assert end.astimezone(UTC) == datetime(2026, 12, 16, 21, tzinfo=UTC)


def test_allows_a_full_31_day_window():
    assert AtlasQuery(start="2026-12-01", end="2026-12-31")
