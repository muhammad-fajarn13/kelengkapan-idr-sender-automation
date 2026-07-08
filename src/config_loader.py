"""Load and validate the to_send.json division config."""

import json
import logging
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import List

logger = logging.getLogger(__name__)

DATE_FORMAT = "%d-%m-%Y"


@dataclass
class DivisionConfig:
    key: str
    email: str
    source_file: Path
    idr_meeting: date
    folder_link: str


def load_config(config_path: Path) -> List[DivisionConfig]:
    """Read to_send.json and return valid division configs.

    Entries with missing fields or bad data are logged and skipped so one
    broken division does not stop the rest from being processed.
    """
    raw = json.loads(config_path.read_text(encoding="utf-8"))
    base_dir = config_path.resolve().parent

    configs: List[DivisionConfig] = []
    for key, entry in raw.items():
        try:
            email = entry["email"]
            source_file = entry["source_file"]
            idr_meeting_raw = entry["idr_meeting"]
            folder_link = entry["folder_link"]
        except KeyError as exc:
            logger.error("Divisi %s: field %s hilang di to_send.json, di-skip", key, exc)
            continue

        try:
            idr_meeting = datetime.strptime(idr_meeting_raw, DATE_FORMAT).date()
        except ValueError:
            logger.error(
                "Divisi %s: idr_meeting '%s' bukan format %s, di-skip",
                key, idr_meeting_raw, DATE_FORMAT,
            )
            continue

        source_path = Path(source_file)
        if not source_path.is_absolute():
            source_path = base_dir / source_path

        configs.append(
            DivisionConfig(
                key=key,
                email=email,
                source_file=source_path,
                idr_meeting=idr_meeting,
                folder_link=folder_link,
            )
        )

    return configs
