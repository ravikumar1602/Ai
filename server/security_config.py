from dataclasses import dataclass
import datetime
import os
from pathlib import Path
import secrets
import string

import jwt


ROOT_DIR = Path(__file__).resolve().parents[1]
SECURITY_ENV_PATH = ROOT_DIR / "server" / "runtime_security.env"
JWT_ALGO = "HS256"
DEFAULT_TOKEN_TTL_HOURS = 720


class SecurityConfigError(Exception):
    pass


@dataclass(frozen=True)
class SecuritySettings:
    jwt_secret: str
    pairing_code: str
    token_ttl_hours: int
    tls_certfile: str | None
    tls_keyfile: str | None
    tls_ca_certs: str | None

    @property
    def tls_enabled(self) -> bool:
        return bool(self.tls_certfile and self.tls_keyfile)

    @property
    def websocket_scheme(self) -> str:
        return "wss" if self.tls_enabled else "ws"

    @property
    def http_scheme(self) -> str:
        return "https" if self.tls_enabled else "http"


def load_security_settings() -> SecuritySettings:
    file_values = _load_runtime_file()

    jwt_secret = os.getenv(
        "JARVIS_JWT_SECRET",
        file_values["JARVIS_JWT_SECRET"],
    )
    pairing_code = os.getenv(
        "JARVIS_PAIRING_CODE",
        file_values["JARVIS_PAIRING_CODE"],
    )
    token_ttl_raw = os.getenv(
        "JARVIS_TOKEN_TTL_HOURS",
        file_values.get("JARVIS_TOKEN_TTL_HOURS", str(DEFAULT_TOKEN_TTL_HOURS)),
    )

    try:
        token_ttl_hours = max(1, int(token_ttl_raw))
    except ValueError as exc:
        raise SecurityConfigError("Invalid JARVIS_TOKEN_TTL_HOURS value") from exc

    tls_certfile = _optional_path(os.getenv("JARVIS_TLS_CERT_FILE"))
    tls_keyfile = _optional_path(os.getenv("JARVIS_TLS_KEY_FILE"))
    tls_ca_certs = _optional_path(os.getenv("JARVIS_TLS_CA_CERTS"))

    return SecuritySettings(
        jwt_secret=jwt_secret,
        pairing_code=pairing_code,
        token_ttl_hours=token_ttl_hours,
        tls_certfile=tls_certfile,
        tls_keyfile=tls_keyfile,
        tls_ca_certs=tls_ca_certs,
    )


def create_access_token(device_id: str) -> str:
    settings = load_security_settings()
    payload = {
        "device_id": device_id,
        "scope": "jarvis-mobile",
        "exp": datetime.datetime.utcnow()
        + datetime.timedelta(hours=settings.token_ttl_hours),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=JWT_ALGO)


def verify_access_token(token: str) -> dict:
    settings = load_security_settings()

    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[JWT_ALGO])
    except jwt.ExpiredSignatureError as exc:
        raise SecurityConfigError("Access token expired") from exc
    except jwt.InvalidTokenError as exc:
        raise SecurityConfigError("Invalid access token") from exc

    if payload.get("scope") != "jarvis-mobile":
        raise SecurityConfigError("Invalid token scope")

    return payload


def validate_pairing_code(pairing_code: str | None) -> bool:
    if not pairing_code:
        return False

    settings = load_security_settings()
    return secrets.compare_digest(pairing_code.strip(), settings.pairing_code)


def build_uvicorn_ssl_kwargs() -> dict:
    settings = load_security_settings()

    if bool(settings.tls_certfile) != bool(settings.tls_keyfile):
        raise SecurityConfigError(
            "Both JARVIS_TLS_CERT_FILE and JARVIS_TLS_KEY_FILE must be set together"
        )

    if not settings.tls_enabled:
        return {}

    kwargs = {
        "ssl_certfile": settings.tls_certfile,
        "ssl_keyfile": settings.tls_keyfile,
    }

    if settings.tls_ca_certs:
        kwargs["ssl_ca_certs"] = settings.tls_ca_certs

    return kwargs


def _load_runtime_file() -> dict[str, str]:
    if not SECURITY_ENV_PATH.exists():
        _write_runtime_file()

    values: dict[str, str] = {}

    for raw_line in SECURITY_ENV_PATH.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        values[key.strip()] = value.strip()

    return values


def _write_runtime_file() -> None:
    SECURITY_ENV_PATH.parent.mkdir(parents=True, exist_ok=True)

    jwt_secret = secrets.token_urlsafe(48)
    pairing_code = _generate_pairing_code()

    contents = "\n".join(
        [
            "# Auto-generated JARVIS security settings.",
            "# Keep this file private. New devices must use the pairing code below.",
            f"JARVIS_JWT_SECRET={jwt_secret}",
            f"JARVIS_PAIRING_CODE={pairing_code}",
            f"JARVIS_TOKEN_TTL_HOURS={DEFAULT_TOKEN_TTL_HOURS}",
            "",
        ]
    )

    SECURITY_ENV_PATH.write_text(contents, encoding="utf-8")


def _generate_pairing_code() -> str:
    alphabet = string.ascii_uppercase + string.digits
    chunks = [
        "".join(secrets.choice(alphabet) for _ in range(4))
        for _ in range(3)
    ]
    return "-".join(chunks)


def _optional_path(value: str | None) -> str | None:
    if value is None:
        return None

    cleaned = value.strip()
    return cleaned or None
