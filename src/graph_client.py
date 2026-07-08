"""Send mail via Microsoft Graph using app-only (client credentials) auth."""

import os
from dataclasses import dataclass
from typing import Optional

import msal
import requests

GRAPH_SCOPE = ["https://graph.microsoft.com/.default"]


class GraphSendError(Exception):
    """Raised when token acquisition or the Graph sendMail call fails."""


@dataclass
class GraphConfig:
    tenant_id: str
    client_id: str
    client_secret: str
    sender_upn: str

    @classmethod
    def from_env(cls) -> "GraphConfig":
        missing = [
            name for name in ("TENANT_ID", "CLIENT_ID", "CLIENT_SECRET", "SENDER_UPN")
            if not os.environ.get(name)
        ]
        if missing:
            raise GraphSendError(
                "Environment variable belum diisi: " + ", ".join(missing) +
                " (lihat .env.example / spec-driven 11.7)"
            )
        return cls(
            tenant_id=os.environ["TENANT_ID"],
            client_id=os.environ["CLIENT_ID"],
            client_secret=os.environ["CLIENT_SECRET"],
            sender_upn=os.environ["SENDER_UPN"],
        )


def _get_access_token(config: GraphConfig) -> str:
    app = msal.ConfidentialClientApplication(
        client_id=config.client_id,
        client_credential=config.client_secret,
        authority=f"https://login.microsoftonline.com/{config.tenant_id}",
    )
    result = app.acquire_token_for_client(scopes=GRAPH_SCOPE)
    if "access_token" not in result:
        raise GraphSendError(
            f"Gagal ambil access token: {result.get('error_description', result)}"
        )
    return result["access_token"]


def send_mail(
    config: GraphConfig,
    to_email: str,
    subject: str,
    body_html: str,
    cc_email: Optional[str] = None,
) -> None:
    token = _get_access_token(config)
    url = f"https://graph.microsoft.com/v1.0/users/{config.sender_upn}/sendMail"

    message = {
        "subject": subject,
        "body": {"contentType": "HTML", "content": body_html},
        "toRecipients": [{"emailAddress": {"address": to_email}}],
    }
    if cc_email:
        message["ccRecipients"] = [{"emailAddress": {"address": cc_email}}]

    response = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        json={"message": message, "saveToSentItems": "true"},
        timeout=30,
    )
    if response.status_code >= 300:
        raise GraphSendError(
            f"Graph sendMail gagal ({response.status_code}): {response.text}"
        )
