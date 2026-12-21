import base64
import hashlib
import hmac
import re
import time
from uuid import UUID

from app.config import get_settings
from app.errors import ApiError


def ice_servers(tenant: UUID, operator: UUID) -> list[dict[str, str | list[str]]]:
    secret = get_settings().voice_turn_secret
    if not secret or not re.fullmatch(r"[0-9a-f]{64}", secret.get_secret_value()):
        raise ApiError("SS-VOICE-0003", "درگاه صدا آماده نیست؛ با پشتیبانی تماس بگیرید.")
    key = secret.get_secret_value().encode()
    identity = hmac.digest(key, tenant.bytes + operator.bytes, hashlib.sha256).hex()[:32]
    username = f"{int(time.time()) + 600}:{identity}"
    # coturn TURN REST authentication requires Base64(HMAC-SHA1(secret, username)).
    credential = base64.b64encode(hmac.digest(key, username.encode(), "sha1")).decode()
    return [
        {
            "urls": [
                "turn:turn.sedasanj.ir:3478?transport=udp",
                "turn:turn.sedasanj.ir:3478?transport=tcp",
                "turns:turn.sedasanj.ir:5349?transport=tcp",
            ],
            "username": username,
            "credential": credential,
        }
    ]
