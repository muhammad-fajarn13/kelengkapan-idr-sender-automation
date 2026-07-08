import json
from datetime import date

from src.config_loader import load_config

SAMPLE_FOLDER_LINK = "https://example.sharepoint.com/folder"


def write_config(tmp_path, data):
    path = tmp_path / "to_send.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_load_valid_config(tmp_path):
    path = write_config(tmp_path, {
        "CSPI": {
            "email": "cspi@example.com",
            "source_file": "cspi.xlsx",
            "idr_meeting": "14-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
    })

    configs = load_config(path)

    assert len(configs) == 1
    assert configs[0].key == "CSPI"
    assert configs[0].email == "cspi@example.com"
    assert configs[0].idr_meeting == date(2026, 7, 14)
    assert configs[0].source_file == tmp_path / "cspi.xlsx"
    assert configs[0].folder_link == SAMPLE_FOLDER_LINK


def test_relative_source_file_resolved_against_config_dir(tmp_path):
    path = write_config(tmp_path, {
        "HRGA": {
            "email": "hrga@example.com",
            "source_file": "data/hrga.xlsx",
            "idr_meeting": "14-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
    })

    configs = load_config(path)

    assert configs[0].source_file == tmp_path / "data" / "hrga.xlsx"


def test_absolute_source_file_kept_as_is(tmp_path):
    absolute = tmp_path / "elsewhere" / "hrga.xlsx"
    path = write_config(tmp_path, {
        "HRGA": {
            "email": "hrga@example.com",
            "source_file": str(absolute),
            "idr_meeting": "14-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
    })

    configs = load_config(path)

    assert configs[0].source_file == absolute


def test_entry_with_missing_field_is_skipped(tmp_path):
    path = write_config(tmp_path, {
        "OK": {
            "email": "ok@example.com",
            "source_file": "ok.xlsx",
            "idr_meeting": "14-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "BROKEN": {"email": "broken@example.com", "idr_meeting": "14-07-2026", "folder_link": SAMPLE_FOLDER_LINK},
    })

    configs = load_config(path)

    assert [c.key for c in configs] == ["OK"]


def test_entry_with_missing_folder_link_is_skipped(tmp_path):
    path = write_config(tmp_path, {
        "OK": {
            "email": "ok@example.com",
            "source_file": "ok.xlsx",
            "idr_meeting": "14-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "NOLINK": {"email": "nolink@example.com", "source_file": "nolink.xlsx", "idr_meeting": "14-07-2026"},
    })

    configs = load_config(path)

    assert [c.key for c in configs] == ["OK"]


def test_entry_with_bad_date_is_skipped(tmp_path):
    path = write_config(tmp_path, {
        "OK": {
            "email": "ok@example.com",
            "source_file": "ok.xlsx",
            "idr_meeting": "14-07-2026",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
        "BADDATE": {
            "email": "bad@example.com",
            "source_file": "bad.xlsx",
            "idr_meeting": "2026-07-14",
            "folder_link": SAMPLE_FOLDER_LINK,
        },
    })

    configs = load_config(path)

    assert [c.key for c in configs] == ["OK"]
