"""Generate sample workbooks + a matching to_send.json under tests/fixtures/
so the whole flow can be exercised end-to-end with --dry-run, without needing
real division data or Microsoft Graph credentials.

Usage (from project root):
    python scripts/generate_sample_fixtures.py
    python -m src.main --dry-run --config tests/fixtures/sample_to_send.json --today 2026-07-08
"""

import json
from pathlib import Path

import openpyxl

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "tests" / "fixtures"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SAMPLE_FOLDER_LINK = "https://example.sharepoint.com/sample-folder"


def make_workbook(path: Path, headers: list, jul_value) -> None:
    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.append(headers)
    row2 = [jul_value if h == "Jul" else 5 for h in headers]
    sheet.append(row2)
    wb.save(path)


def main() -> None:
    FIXTURES_DIR.mkdir(parents=True, exist_ok=True)

    make_workbook(FIXTURES_DIR / "sample_status_2.xlsx", MONTHS, 2)
    make_workbook(FIXTURES_DIR / "sample_status_3.xlsx", MONTHS, 3)
    make_workbook(FIXTURES_DIR / "sample_status_4.xlsx", MONTHS, 4)
    make_workbook(FIXTURES_DIR / "sample_status_5.xlsx", MONTHS, 5)
    make_workbook(FIXTURES_DIR / "sample_status_invalid.xlsx", MONTHS, 9)
    make_workbook(FIXTURES_DIR / "sample_missing_month.xlsx", MONTHS[:6], 5)  # Jan..Jun only, no Jul

    to_send = {
        "STATUS2": {
            "email": "status2@example.com",
            "source_file": str(FIXTURES_DIR / "sample_status_2.xlsx"),
            "idr_meeting": "08-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "STATUS3": {
            "email": "status3@example.com",
            "source_file": str(FIXTURES_DIR / "sample_status_3.xlsx"),
            "idr_meeting": "08-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "STATUS4": {
            "email": "status4@example.com",
            "source_file": str(FIXTURES_DIR / "sample_status_4.xlsx"),
            "idr_meeting": "08-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "STATUS5": {
            "email": "status5@example.com",
            "source_file": str(FIXTURES_DIR / "sample_status_5.xlsx"),
            "idr_meeting": "08-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "STATUS_INVALID": {
            "email": "invalid@example.com",
            "source_file": str(FIXTURES_DIR / "sample_status_invalid.xlsx"),
            "idr_meeting": "08-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "MISSING_MONTH": {
            "email": "missing@example.com",
            "source_file": str(FIXTURES_DIR / "sample_missing_month.xlsx"),
            "idr_meeting": "08-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "BEFORE_MEETING": {
            "email": "before@example.com",
            "source_file": str(FIXTURES_DIR / "sample_status_5.xlsx"),
            "idr_meeting": "31-12-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "OUTSIDE_WINDOW": {
            "email": "outside@example.com",
            "source_file": str(FIXTURES_DIR / "sample_status_5.xlsx"),
            "idr_meeting": "14-05-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
    }
    (FIXTURES_DIR / "sample_to_send.json").write_text(
        json.dumps(to_send, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(f"Fixtures ditulis ke {FIXTURES_DIR}")


if __name__ == "__main__":
    main()
