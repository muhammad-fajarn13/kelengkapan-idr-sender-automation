"""Render email subject/body per status code.

Wording is a v1 draft (see spec-driven/01-sending-email-automation.md, section 6/11.6)
and is expected to be revised after the user reviews real sends — kept in one place
so that revision only touches this file.
"""

from dataclasses import dataclass

_FOLDER_LINE = (
    '<p>Folder Daftar Hadir &amp; MoM IDR : <a href="{folder_link}">{folder_link}</a></p>'
)

_SIGNATURE = (
    "<p>Thanks and Regards,</p>"
    "<p>&nbsp;</p>"
    "<p>&nbsp;</p>"
    "<p><strong>Corporate Strategy, Planning and Improvement</strong><br>"
    "Triputra Visi Energi | TRIVE</p>"
    "<p>Menara Astra Lantai 35, Jl. Jend. Sudirman Kav. 5 - 6, Jakarta Pusat 10220</p>"
)

_BODIES = {
    2: (
        "Reminder: Kelengkapan IDR {divisi} — Periode {periode_performa}",
        "<p>Yth. Tim {divisi},</p>"
        "<p>Kami informasikan bahwa Anda <strong>belum mengirimkan</strong> kelengkapan IDR berupa "
        "<strong>MoM</strong> dan <strong>Daftar Hadir</strong> untuk periode performa "
        "<strong>{periode_performa}</strong>. Mohon segera dilengkapi.</p>",
    ),
    3: (
        "Reminder: Kelengkapan IDR {divisi} — Periode {periode_performa}",
        "<p>Yth. Tim {divisi},</p>"
        "<p>Kami informasikan bahwa Anda <strong>baru mengirimkan salah satu</strong> kelengkapan IDR "
        "(MoM <strong>atau</strong> Daftar Hadir) untuk periode performa "
        "<strong>{periode_performa}</strong>. Mohon segera dilengkapi dokumen yang masih kurang.</p>",
    ),
    4: (
        "Terima Kasih — Kelengkapan IDR {divisi} — Periode {periode_performa}",
        "<p>Yth. Tim {divisi},</p>"
        "<p>Terima kasih atas kelengkapan IDR (MoM dan Daftar Hadir) yang telah dikirimkan untuk periode "
        "performa <strong>{periode_performa}</strong>. Sebagai catatan, pengiriman tersebut "
        "<strong>tidak tepat di hari-H</strong> IDR Meeting ({tanggal_idr_meeting}). Mohon diperhatikan "
        "ketepatan waktu pengiriman untuk periode berikutnya.</p>",
    ),
    5: (
        "Terima Kasih — Kelengkapan IDR {divisi} — Periode {periode_performa}",
        "<p>Yth. Tim {divisi},</p>"
        "<p>Terima kasih atas kelengkapan IDR (MoM dan Daftar Hadir) yang telah dikirimkan "
        "<strong>tepat waktu</strong> di hari-H IDR Meeting ({tanggal_idr_meeting}) untuk periode performa "
        "<strong>{periode_performa}</strong>.</p>",
    ),
}


@dataclass
class RenderedEmail:
    subject: str
    body_html: str


def render(
    division_key: str,
    status_code: int,
    periode_performa: str,
    tanggal_idr_meeting: str,
    folder_link: str,
) -> RenderedEmail:
    if status_code not in _BODIES:
        raise ValueError(f"Tidak ada template untuk status_code={status_code}")

    subject_tpl, body_tpl = _BODIES[status_code]
    fmt_kwargs = {
        "divisi": division_key,
        "periode_performa": periode_performa,
        "tanggal_idr_meeting": tanggal_idr_meeting,
    }
    body_html = (
        body_tpl.format(**fmt_kwargs)
        + _FOLDER_LINE.format(folder_link=folder_link)
        + _SIGNATURE
    )
    return RenderedEmail(
        subject=subject_tpl.format(**fmt_kwargs),
        body_html=body_html,
    )
