"""Read the month header (row 1) and status code (row 2) from a division workbook."""

from pathlib import Path

import openpyxl


class WorkbookReadError(Exception):
    """Raised when the workbook cannot be opened or its shape is unexpected."""


class MonthHeaderNotFound(WorkbookReadError):
    """Raised when no column in row 1 matches the requested month abbreviation."""


def read_status_code(source_file: Path, month_abbr: str) -> int:
    """Return the status code in row 2 under the column whose row-1 header
    matches ``month_abbr`` (e.g. "Jul"), case-insensitive.
    """
    if not source_file.exists():
        raise WorkbookReadError(f"File tidak ditemukan: {source_file}")

    try:
        workbook = openpyxl.load_workbook(source_file, read_only=True, data_only=True)
    except Exception as exc:
        raise WorkbookReadError(f"Gagal membuka workbook {source_file}: {exc}") from exc

    try:
        sheet = workbook.worksheets[0]
        header_row = next(sheet.iter_rows(min_row=1, max_row=1, values_only=True), None)
        if header_row is None:
            raise WorkbookReadError(f"Workbook {source_file} tidak punya row 1 (header)")

        col_index = None
        for idx, value in enumerate(header_row):
            if value is not None and str(value).strip().lower() == month_abbr.lower():
                col_index = idx
                break

        if col_index is None:
            raise MonthHeaderNotFound(
                f"Header bulan '{month_abbr}' tidak ditemukan di {source_file}"
            )

        row2 = next(sheet.iter_rows(min_row=2, max_row=2, values_only=True), None)
        if row2 is None or col_index >= len(row2):
            raise WorkbookReadError(
                f"Workbook {source_file} tidak punya value row 2 untuk kolom '{month_abbr}'"
            )

        value = row2[col_index]
        try:
            return int(value)
        except (TypeError, ValueError) as exc:
            raise WorkbookReadError(
                f"Value row 2 kolom '{month_abbr}' di {source_file} bukan angka: {value!r}"
            ) from exc
    finally:
        workbook.close()
