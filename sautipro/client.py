import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Optional

VERSION = "1.0.0"


class SautiProError(Exception):
    """The API said no, or could not be reached. ``code`` is the API's status, e.g. insufficient_balance."""

    def __init__(self, message: str, http_status: int = 0, code: Optional[str] = None, response: Optional[dict] = None):
        super().__init__(message)
        self.http_status = http_status
        self.code = code
        self.response = response or {}
        self.retry_after = int(self.response["retry_after"]) if self.response.get("retry_after") is not None else None


class SautiPro:
    """
    sp = SautiPro("SP-your-key")
    sp.sms("254712345678", "Your order has shipped", sender_id="ACMEFOODS")
    """

    def __init__(self, api_key: str, base_url: Optional[str] = None, timeout: int = 30):
        if not api_key:
            raise ValueError("SautiPro: an API key is required")
        self.api_key = api_key
        self.base_url = (base_url or "https://api.sautipro.co.ke").rstrip("/")
        self.timeout = timeout

    # ---- SMS and WhatsApp ---------------------------------------------------------------------

    def sms(self, to: str, message: str, **options: Any) -> dict:
        """Options: sender_id, send_at (ISO date, up to 90 days ahead), dry_run."""
        return self.post("/api/sms/send", {"to": to, "message": message, **options})

    def whatsapp(self, session_id: str, to: str, message: str, **options: Any) -> dict:
        """Options: send_at, dry_run. Messages are queued and paced to keep the number safe."""
        return self.post("/api/whatsapp/send", {"session_id": session_id, "to": to, "message": message, **options})

    def whatsapp_media(self, session_id: str, to: str, type: str, url: str, **options: Any) -> dict:
        """type: image, video, audio or document. Options: caption, filename."""
        return self.post("/api/whatsapp/send-media", {"session_id": session_id, "to": to, "type": type, "url": url, **options})

    def notify(self, to: str, message: str, **options: Any) -> dict:
        """WhatsApp first, SMS if WhatsApp can't. Options: sender_id, whatsapp_session_id."""
        return self.post("/api/notifications/send", {"to": to, "message": message, **options})

    # ---- One-time codes -----------------------------------------------------------------------

    def send_otp(self, to: str, **options: Any) -> dict:
        """Options: channel (auto|whatsapp|sms|voice), length, expiry_minutes, message, sender_id, session_id, reference."""
        return self.post("/api/otp/send", {"to": to, **options})

    def verify_otp(self, otp_id_or_phone: str, code: str) -> dict:
        key = "otp_id" if otp_id_or_phone.upper().startswith("OTP") else "to"
        return self.post("/api/otp/verify", {key: otp_id_or_phone, "code": code})

    def check_otp(self, otp_id_or_phone: str, code: str) -> bool:
        """True or False instead of raising for a wrong, expired or used code."""
        try:
            return bool(self.verify_otp(otp_id_or_phone, code).get("verified"))
        except SautiProError as e:
            if e.code and e.code.startswith("otp_"):
                return False
            raise

    # ---- Scheduled and account ----------------------------------------------------------------

    def scheduled(self, **query: Any) -> dict:
        return self.get("/api/scheduled/list", **query)

    def cancel_scheduled(self, scheduled_id: str) -> dict:
        return self.post("/api/scheduled/cancel/" + urllib.parse.quote(scheduled_id, safe=""))

    def balance(self) -> dict:
        return self.get("/api/account/balance")

    def account(self) -> dict:
        return self.get("/api/account/details")

    # ---- Anything else ------------------------------------------------------------------------

    def get(self, path: str, **query: Any) -> dict:
        qs = urllib.parse.urlencode({k: v for k, v in query.items() if v is not None})
        return self.request("GET", path + ("?" + qs if qs else ""))

    def post(self, path: str, body: Optional[Dict[str, Any]] = None) -> dict:
        return self.request("POST", path, body or {})

    def request(self, method: str, path: str, body: Optional[dict] = None) -> dict:
        data = json.dumps(body).encode() if body is not None and method != "GET" else None
        req = urllib.request.Request(
            self.base_url + "/" + path.lstrip("/"),
            data=data,
            method=method,
            headers={
                "X-API-Key": self.api_key,
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "sautipro-python/" + VERSION,
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as res:
                status, raw = res.status, res.read()
        except urllib.error.HTTPError as e:
            status, raw = e.code, e.read()
        except (urllib.error.URLError, OSError) as e:
            raise SautiProError("Could not reach Sauti Pro: %s" % e) from e

        try:
            payload = json.loads(raw.decode() or "{}")
        except ValueError:
            raise SautiProError("Unexpected response (HTTP %d)" % status, status)
        if not isinstance(payload, dict):
            raise SautiProError("Unexpected response (HTTP %d)" % status, status)
        if status >= 400 or payload.get("success") is False:
            msg = payload.get("error") or payload.get("message") or "Request failed (HTTP %d)" % status
            raise SautiProError(msg if isinstance(msg, str) else json.dumps(msg), status, payload.get("status"), payload)
        return payload
