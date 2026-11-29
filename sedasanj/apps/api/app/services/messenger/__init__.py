"""Messenger adapters: Telegram, Bale, Rubika and Soroush Plus.

`registry.build_bot(platform, token)` is the only entry point callers need; everything else in this
package is wire-format detail that must not leak upward.
"""

from app.services.messenger.base import (
    BotIdentity,
    Capabilities,
    InboundUpdate,
    MessengerBot,
    MessengerSendError,
    OutboundFile,
    SendResult,
    code_for,
)
from app.services.messenger.chunking import first_paragraphs, split_text, to_parts, to_plain_text
from app.services.messenger.registry import (
    PLATFORM_ORDER,
    PLATFORMS,
    PlatformSpec,
    build_bot,
    capabilities_for,
    get_platform,
    webhook_path,
)

__all__ = [
    "BotIdentity",
    "Capabilities",
    "InboundUpdate",
    "MessengerBot",
    "MessengerSendError",
    "OutboundFile",
    "PLATFORMS",
    "PLATFORM_ORDER",
    "PlatformSpec",
    "SendResult",
    "build_bot",
    "capabilities_for",
    "code_for",
    "first_paragraphs",
    "get_platform",
    "split_text",
    "to_parts",
    "to_plain_text",
    "webhook_path",
]
