import hmac
import re
from uuid import UUID, uuid5

from pydantic import SecretStr

from app.services.voice_tunnels import check_address

# Deployment denylist, not an exhaustive international emergency-number registry.
EMERGENCY = frozenset({"000", "110", "112", "115", "125", "911", "999"})


def trunk_name(tenant: UUID, host: UUID, module_key: UUID) -> str:
    return f"t{uuid5(tenant, host.hex + module_key.hex).hex}"


def browser_name(tenant: UUID, host: UUID, user: UUID, secret: SecretStr) -> str:
    scope = host.hex + user.hex + secret.get_secret_value()
    return f"b{uuid5(tenant, scope).hex}"


def password(key: SecretStr, name: str, generation: str) -> SecretStr:
    value = key.get_secret_value()
    if not re.fullmatch(r"[0-9a-f]{64}", value):
        raise ValueError("Invalid gateway configuration")
    data = f"sip:v1:{name}:{generation}".encode()
    return SecretStr(hmac.digest(value.encode(), data, "sha256").hex())


def _peer(name: str, kind: str, password: SecretStr) -> str:
    value = password.get_secret_value()
    if not re.fullmatch(r"[0-9a-f]{48,64}", value):
        raise ValueError("Invalid gateway password format")
    # Each tab/device registers its own contact; every device rings and the
    # first answer wins. The trunk keeps the template's single-contact replace.
    # Qualify WebSocket contacts so the inherited remove_unavailable=yes can
    # reclaim stale slots without displacing another live browser.
    contacts = (
        "max_contacts=5\nremove_existing=no\nqualify_frequency=20\nqualify_timeout=3.0\n"
        if kind == "browser"
        else ""
    )
    return f"""[{name}](voice-aor)
{contacts}[{name}-auth]
type=auth
auth_type=userpass
username={name}
password={value}
[{name}](voice-{kind})
aors={name}
auth={name}-auth
context=from-{name}
"""


def render_gateway(
    tenant: UUID,
    host: UUID,
    trunk_secret: SecretStr,
    operators: dict[str, tuple[UUID, SecretStr]],
    *,
    module_key: UUID,
    tunnel_address: str | None = None,
) -> tuple[str, str]:
    """Return private PJSIP and dialplan fragments for one bound PBX."""
    trunk = trunk_name(tenant, host, module_key)
    peers = [_peer(trunk, "trunk", trunk_secret)]
    if tunnel_address is not None:
        check_address(tunnel_address)
        peers[0] += f"transport=voice-private\ndeny=0.0.0.0/0\npermit={tunnel_address}/32\n"
    routes = [f"[from-{trunk}]"]
    outgoing = []
    seen: set[UUID] = set()
    for extension, (user, secret) in sorted(operators.items()):
        if not re.fullmatch(r"[1-9][0-9]{1,7}", extension) or extension in EMERGENCY:
            raise ValueError("Invalid voice extension")
        if user in seen:
            raise ValueError("Duplicate operator")
        seen.add(user)
        browser = browser_name(tenant, host, user, secret)
        # SIP.js drops OPTIONS and INVITE when the From host is a Docker ID
        # beginning with a digit. Publish the domain together with qualification.
        peers.append(
            _peer(browser, "browser", secret)
            + f"from_domain=voice.sedasanj.ir\ncallerid=<{extension}>\n"
        )
        if tunnel_address is not None:
            peers[-1] += "deny=10.203.0.0/16\n"
        routes.extend(
            [
                f"exten => {extension},1,Set(VOICE_CONTACTS=${{PJSIP_DIAL_CONTACTS({browser})}})",
                "same => n,GotoIf($[${LEN(${VOICE_CONTACTS})} = 0]?offline)",
                "same => n,Dial(${VOICE_CONTACTS},45,i)",
                "same => n,Hangup()",
                "same => n(offline),Hangup(20)",
            ]
        )
        outgoing.extend(
            [
                f"[from-{browser}]",
                # The PBX treats the trunk like any authenticated peer, so the browser's
                # extension must travel as caller ID instead of the shared trunk identity.
                f"exten => _[+0-9]!,1,Set(CALLERID(num)={extension})",
                f"same => n,Goto(out-{trunk},${{EXTEN}},1)",
            ]
        )
    outgoing.append(f"[out-{trunk}]")
    # FreePBX is the policy authority for numeric destinations. Feature codes stay
    # disabled until each feature has an explicit browser authorization policy.
    outgoing.extend(
        [
            'exten => _[+0-9]!,1,GotoIf(${REGEX("^[+]?[0-9]{1,32}$" ${EXTEN})}?:deny)',
            'same => n,GotoIf(${REGEX("^[+]?(0+|0*(110|112|115|125|911|999))$" ${EXTEN})}?deny)',
            f"same => n,Dial(PJSIP/${{EXTEN}}@{trunk},60,i)",
            "same => n,Hangup()",
            "same => n(deny),Hangup(21)",
        ]
    )
    return "\n".join(peers), "\n".join(routes + outgoing) + "\n"
