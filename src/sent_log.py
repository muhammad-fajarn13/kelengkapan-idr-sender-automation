"""Track which divisions already got an email today, to avoid duplicate sends
if the script is re-run manually the same day (see spec section 5 / 11.5)."""

import json
from datetime import date, datetime
from pathlib import Path
from typing import List, TypedDict


class SentRecord(TypedDict):
    division: str
    date: str
    status_code: int
    timestamp: str


def load_log(path: Path) -> List[SentRecord]:
    if not path.exists():
        return []
    return json.loads(path.read_text(encoding="utf-8"))


def has_sent_today(records: List[SentRecord], division_key: str, today: date) -> bool:
    today_iso = today.isoformat()
    return any(r["division"] == division_key and r["date"] == today_iso for r in records)


def record_sent(path: Path, records: List[SentRecord], division_key: str, today: date, status_code: int) -> None:
    records.append(
        SentRecord(
            division=division_key,
            date=today.isoformat(),
            status_code=status_code,
            timestamp=datetime.now().isoformat(timespec="seconds"),
        )
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
