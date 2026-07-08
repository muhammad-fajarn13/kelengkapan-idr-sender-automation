"""Entry point for the IDR completeness email automation.

Can be run either as a module from the project root:
    python -m src.main               # live run (needs .env with Graph credentials)
    python -m src.main --dry-run     # render emails and log them, nothing is sent
or directly as a script (e.g. the IDE's "Run" button):
    python src/main.py --dry-run
"""

import argparse
import logging
import os
import sys
from datetime import date, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    # Lets "python src/main.py" (run directly, e.g. from an IDE) resolve the
    # `src` package the same way "python -m src.main" does.
    sys.path.insert(0, str(PROJECT_ROOT))

from src import config_loader, email_templates, sent_log, status_evaluator, workbook_reader
from src.graph_client import GraphConfig, GraphSendError, send_mail
from src.workbook_reader import MonthHeaderNotFound

DEFAULT_CONFIG_PATH = PROJECT_ROOT / "to_send.json"
SENT_LOG_PATH = PROJECT_ROOT / "logs" / "sent_log.json"
APP_LOG_PATH = PROJECT_ROOT / "logs" / "app.log"
DEFAULT_CC_EMAIL = "muhammad.fajar@triputraenergi.com"
DEFAULT_SENDER_UPN = "management.development@triputraenergi.com"
JAKARTA_TZ = ZoneInfo("Asia/Jakarta")

logger = logging.getLogger(__name__)


def setup_logging() -> None:
    APP_LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    handlers = [
        logging.StreamHandler(sys.stdout),
        RotatingFileHandler(APP_LOG_PATH, maxBytes=1_000_000, backupCount=3, encoding="utf-8"),
    ]
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Kirim email reminder/ucapan kelengkapan IDR.")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Render email dan log isinya, tanpa benar-benar mengirim via Microsoft Graph.",
    )
    parser.add_argument(
        "--config", type=Path, default=DEFAULT_CONFIG_PATH,
        help="Path ke to_send.json (default: root project).",
    )
    parser.add_argument(
        "--today", type=str, default=None,
        help="Override tanggal 'hari ini' (format YYYY-MM-DD), untuk testing.",
    )
    return parser.parse_args()


def run(args: argparse.Namespace) -> int:
    load_dotenv(PROJECT_ROOT / ".env")

    today = date.fromisoformat(args.today) if args.today else datetime.now(JAKARTA_TZ).date()

    logger.info("Mulai run untuk tanggal %s (dry_run=%s)", today.isoformat(), args.dry_run)

    graph_config = None
    if not args.dry_run:
        try:
            graph_config = GraphConfig.from_env()
        except GraphSendError as exc:
            logger.error("Tidak bisa live-send: %s", exc)
            return 1

    cc_email = os.environ.get("CC_EMAIL", DEFAULT_CC_EMAIL)

    divisions = config_loader.load_config(args.config)
    if not divisions:
        logger.warning("Tidak ada divisi valid di %s", args.config)
        return 0

    records = sent_log.load_log(SENT_LOG_PATH)

    sent_count = 0
    skip_count = 0
    error_count = 0

    for division in divisions:
        try:
            evaluation = status_evaluator.evaluate(division, today)

            if evaluation.action == status_evaluator.Action.SKIP_BEFORE_MEETING:
                logger.info("Divisi %s: skip, today < idr_meeting (%s)", division.key, division.idr_meeting)
                skip_count += 1
                continue

            if evaluation.action == status_evaluator.Action.SKIP_OUTSIDE_WINDOW:
                logger.info(
                    "Divisi %s: skip, di luar bulan idr_meeting (today=%s, idr_meeting=%s)",
                    division.key, today, division.idr_meeting,
                )
                skip_count += 1
                continue

            try:
                status_code = workbook_reader.read_status_code(division.source_file, evaluation.month_abbr)
            except MonthHeaderNotFound as exc:
                logger.warning("Divisi %s: %s, skip", division.key, exc)
                skip_count += 1
                continue

            if status_code not in (2, 3, 4, 5):
                logger.info("Divisi %s: skip, status_code=%s tidak perlu email", division.key, status_code)
                skip_count += 1
                continue

            if sent_log.has_sent_today(records, division.key, today):
                logger.info("Divisi %s: skip, sudah terkirim hari ini (sent-log)", division.key)
                skip_count += 1
                continue

            rendered = email_templates.render(
                division.key, status_code, evaluation.periode_performa, evaluation.idr_meeting_label,
                division.folder_link,
            )

            if args.dry_run:
                logger.info(
                    "[DRY-RUN] Divisi %s -> to=%s cc=%s from=%s\nSubject: %s\nBody: %s",
                    division.key, division.email, cc_email, DEFAULT_SENDER_UPN,
                    rendered.subject, rendered.body_html,
                )
            else:
                send_mail(
                    graph_config,
                    to_email=division.email,
                    subject=rendered.subject,
                    body_html=rendered.body_html,
                    cc_email=cc_email,
                )
                sent_log.record_sent(SENT_LOG_PATH, records, division.key, today, status_code)
                logger.info("Divisi %s: email terkirim (status_code=%s)", division.key, status_code)

            sent_count += 1

        except Exception:
            logger.exception("Divisi %s: gagal diproses, lanjut ke divisi berikutnya", division.key)
            error_count += 1

    logger.info(
        "Selesai. total=%d terkirim/dry-run=%d skip=%d error=%d",
        len(divisions), sent_count, skip_count, error_count,
    )
    return 0


def main() -> None:
    setup_logging()
    args = parse_args()
    sys.exit(run(args))


if __name__ == "__main__":
    main()
