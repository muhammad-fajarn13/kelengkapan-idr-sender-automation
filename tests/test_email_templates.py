import pytest

from src.email_templates import render

FOLDER_LINK = "https://trimegatara.sharepoint.com/:f:/s/CPIP/example"


@pytest.mark.parametrize("status_code", [2, 3, 4, 5])
def test_render_known_status_codes(status_code):
    rendered = render("CSPI", status_code, "Juni 2026", "14 Juli 2026", FOLDER_LINK)

    assert "CSPI" in rendered.subject
    assert "Juni 2026" in rendered.subject
    assert "CSPI" in rendered.body_html
    assert "Juni 2026" in rendered.body_html


def test_render_status_4_and_5_mention_meeting_date():
    for status_code in (4, 5):
        rendered = render("CSPI", status_code, "Juni 2026", "14 Juli 2026", FOLDER_LINK)
        assert "14 Juli 2026" in rendered.body_html


@pytest.mark.parametrize("status_code", [2, 3, 4, 5])
def test_render_includes_folder_link(status_code):
    rendered = render("CSPI", status_code, "Juni 2026", "14 Juli 2026", FOLDER_LINK)

    assert f'href="{FOLDER_LINK}"' in rendered.body_html
    assert "Folder Daftar Hadir &amp; MoM IDR :" in rendered.body_html


def test_render_unknown_status_code_raises():
    with pytest.raises(ValueError):
        render("CSPI", 1, "Juni 2026", "14 Juli 2026", FOLDER_LINK)
