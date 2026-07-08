from datetime import date

from src.config_loader import DivisionConfig
from src.status_evaluator import Action, evaluate, previous_month_label


def make_division(idr_meeting: date) -> DivisionConfig:
    return DivisionConfig(
        key="CSPI", email="cspi@example.com", source_file="cspi.xlsx", idr_meeting=idr_meeting,
        folder_link="https://example.sharepoint.com/folder",
    )


def test_skip_before_meeting():
    division = make_division(date(2026, 7, 14))
    result = evaluate(division, today=date(2026, 7, 10))
    assert result.action == Action.SKIP_BEFORE_MEETING


def test_evaluate_on_meeting_day():
    division = make_division(date(2026, 7, 14))
    result = evaluate(division, today=date(2026, 7, 14))
    assert result.action == Action.EVALUATE
    assert result.month_abbr == "Jul"
    assert result.periode_performa == "Juni 2026"
    assert result.idr_meeting_label == "14 Juli 2026"


def test_evaluate_after_meeting_day_same_month():
    division = make_division(date(2026, 7, 14))
    result = evaluate(division, today=date(2026, 7, 25))
    assert result.action == Action.EVALUATE


def test_skip_outside_window_next_month():
    division = make_division(date(2026, 7, 14))
    result = evaluate(division, today=date(2026, 8, 1))
    assert result.action == Action.SKIP_OUTSIDE_WINDOW


def test_skip_outside_window_next_year_same_month():
    division = make_division(date(2025, 7, 14))
    result = evaluate(division, today=date(2026, 7, 14))
    assert result.action == Action.SKIP_OUTSIDE_WINDOW


def test_previous_month_label_wraps_year():
    assert previous_month_label(date(2026, 1, 15)) == "Desember 2025"
