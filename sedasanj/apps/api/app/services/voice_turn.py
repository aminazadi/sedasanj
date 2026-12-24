import base64
import hashlib
import hmac
import ipaddress
import re
import time
from uuid import UUID

from app.config import get_settings
from app.errors import ApiError

PUBLIC_TURN_HOST = "turn.sedasanj.ir"
HOSTNAME = re.compile(
    r"(?=.{1,253}$)(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.(?!-)[A-Za-z0-9-]{1,63}(?<!-))*"
)


def _internal_host(host: str) -> str:
    value = host.strip()
    if not value or value.lower() == PUBLIC_TURN_HOST:
        return ""
    try:
        return str(ipaddress.IPv4Address(value))
    except ipaddress.AddressValueError:
        pass
    if HOSTNAME.fullmatch(value):
        return value
    raise ApiError("SS-VOICE-0003", "درگاه صدا آماده نیست؛ با پشتیبانی تماس بگیرید.")


def ice_servers(tenant: UUID, operator: UUID) -> list[dict[str, str | list[str]]]:
    settings = get_settings()
    secret = settings.voice_turn_secret
    if not secret or not re.fullmatch(r"[0-9a-f]{64}", secret.get_secret_value()):
        raise ApiError("SS-VOICE-0003", "درگاه صدا آماده نیست؛ با پشتیبانی تماس بگیرید.")
    key = secret.get_secret_value().encode()
    identity = hmac.digest(key, tenant.bytes + operator.bytes, hashlib.sha256).hex()[:32]
    username = f"{int(time.time()) + 600}:{identity}"
    # coturn TURN REST authentication requires Base64(HMAC-SHA1(secret, username)).
    credential = base64.b64encode(hmac.digest(key, username.encode(), "sha1")).decode()
    servers: list[dict[str, str | list[str]]] = [
        {
            "urls": [
                f"turn:{PUBLIC_TURN_HOST}:3478?transport=udp",
                f"turn:{PUBLIC_TURN_HOST}:3478?transport=tcp",
                f"turns:{PUBLIC_TURN_HOST}:5349?transport=tcp",
            ],
            "username": username,
            "credential": credential,
        }
    ]
    internal = _internal_host(str(getattr(settings, "voice_turn_internal_host", "") or ""))
    if internal:
        servers.append(
            {
                "urls": [
                    f"turn:{internal}:3478?transport=udp",
                    f"turn:{internal}:3478?transport=tcp",
                ],
                "username": username,
                "credential": credential,
            }
        )
    return servers
