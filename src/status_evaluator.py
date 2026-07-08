"""Decide, for a division and today's date, whether an email is due and
compute the human-readable labels used to render it.
"""

import calendar
from dataclasses import dataclass
from datetime import date
from enum import Enum

from .config_loader import DivisionConfig

INDONESIAN_MONTHS = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]


class Action(Enum):
    SKIP_BEFORE_MEETING = "skip_before_meeting"
    SKIP_OUTSIDE_WINDOW = "skip_outside_window"
    EVALUATE = "evaluate"


@dataclass
class Evaluation:
    action: Action
    month_abbr: str = ""
    periode_performa: str = ""
    idr_meeting_label: str = ""


def month_abbr_for(d: date) -> str:
    """3-letter English month abbreviation matching the workbook header format."""
    return calendar.month_abbr[d.month]


def previous_month_label(d: date) -> str:
    year, month = d.year, d.month - 1
    if month == 0:
        month, year = 12, year - 1
    return f"{INDONESIAN_MONTHS[month - 1]} {year}"


def indonesian_date_label(d: date) -> str:
    return f"{d.day} {INDONESIAN_MONTHS[d.month - 1]} {d.year}"


def evaluate(division: DivisionConfig, today: date) -> Evaluation:
    if today < division.idr_meeting:
        return Evaluation(action=Action.SKIP_BEFORE_MEETING)

    if today.month != division.idr_meeting.month or today.year != division.idr_meeting.year:
        return Evaluation(action=Action.SKIP_OUTSIDE_WINDOW)

    return Evaluation(
        action=Action.EVALUATE,
        month_abbr=month_abbr_for(today),
        periode_performa=previous_month_label(division.idr_meeting),
        idr_meeting_label=indonesian_date_label(division.idr_meeting),
    )
