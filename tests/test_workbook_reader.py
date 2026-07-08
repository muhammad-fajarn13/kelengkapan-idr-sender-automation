import openpyxl
import pytest

from src.workbook_reader import MonthHeaderNotFound, WorkbookReadError, read_status_code


def make_workbook(path, headers, row2):
    wb = openpyxl.Workbook()
    sheet = wb.active
    sheet.append(headers)
    sheet.append(row2)
    wb.save(path)


def test_read_status_code_matches_column(tmp_path):
    path = tmp_path / "cspi.xlsx"
    make_workbook(path, ["Jan", "Feb", "Mar"], [5, 2, 4])

    assert read_status_code(path, "Feb") == 2


def test_read_status_code_case_insensitive(tmp_path):
    path = tmp_path / "cspi.xlsx"
    make_workbook(path, ["Jan", "Feb", "Mar"], [5, 2, 4])

    assert read_status_code(path, "feb") == 2


def test_missing_month_header_raises(tmp_path):
    path = tmp_path / "cspi.xlsx"
    make_workbook(path, ["Jan", "Feb", "Mar"], [5, 2, 4])

    with pytest.raises(MonthHeaderNotFound):
        read_status_code(path, "Jul")


def test_missing_file_raises(tmp_path):
    with pytest.raises(WorkbookReadError):
        read_status_code(tmp_path / "does_not_exist.xlsx", "Jul")


def test_non_numeric_row2_value_raises(tmp_path):
    path = tmp_path / "cspi.xlsx"
    make_workbook(path, ["Jan", "Feb"], [5, "belum ada"])

    with pytest.raises(WorkbookReadError):
        read_status_code(path, "Feb")
