import json
from datetime import date

from src.sent_log import has_sent_today, load_log, record_sent


def test_load_log_missing_file_returns_empty(tmp_path):
    assert load_log(tmp_path / "sent_log.json") == []


def test_record_then_has_sent_today(tmp_path):
    log_path = tmp_path / "logs" / "sent_log.json"
    records = load_log(log_path)

    assert has_sent_today(records, "CSPI", date(2026, 7, 14)) is False

    record_sent(log_path, records, "CSPI", date(2026, 7, 14), status_code=5)

    assert has_sent_today(records, "CSPI", date(2026, 7, 14)) is True
    assert has_sent_today(records, "HRGA", date(2026, 7, 14)) is False

    on_disk = json.loads(log_path.read_text(encoding="utf-8"))
    assert on_disk[0]["division"] == "CSPI"
    assert on_disk[0]["status_code"] == 5
