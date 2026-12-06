"""The shape of `scheduled_reports.delivery`, validated once and shared by its two writers.

The API validates a report form before saving it; the generation job re-validates the same JSON
before it acts on it. They must agree exactly, so the model lives here — `routers/scheduled_reports`
imports it for `ReportInput`, and `report_delivery` imports it for the run side. Duplicating it
would let the two drift, and the drift would only show up as a delivery that never happened.

**A channel names a link, never a chat id.** `links.link_view` deliberately never ships a raw
`chat_id` to the panel — only its masked tail — because the chat id is a credential-shaped
identifier for someone else's conversation. A config that stored one would hand it back in every
`GET /v1/scheduled-reports`. So the panel sends the link id it already has, and the server resolves
the platform, the chat id and the title at staging time. That is also the right moment to resolve
them: a revoked link then stops receiving reports without anyone editing the report.

Why one JSONB column rather than tables: the option set is a small nested document that is read
whole and never queried by one of its parts.

`send_hour` applies to the failure digest only. A success report must land when it is generated;
honouring a "send at 08:00" on it would silently delay every finished report by up to a day.
"""

from __future__ import annotations

from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

# All four shipped platforms. `eitaa` stays in the database CHECK and is parseable nowhere: it has
# no adapter, so a report naming it is rejected at save time rather than failing at send time.
DeliveryPlatform = Literal["telegram", "bale", "rubika", "soroush"]
DeliveryRole = Literal["org_admin", "operator", "viewer"]
DeliveryFormat = Literal["pdf", "markdown", "xlsx"]
SendOn = Literal["success", "error", "both"]


class LinkChannel(BaseModel):
    """One already-linked chat, named by the id the panel was given."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["link"] = "link"
    link_id: UUID
    # Shown in the panel and stored for the deliveries ledger; never used to send.
    label: str | None = Field(default=None, max_length=120)


class RoleChannel(BaseModel):
    """Every member of a role who has a linked chat on `platform`, at the time the report runs."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    kind: Literal["role"] = "role"
    platform: DeliveryPlatform
    role: DeliveryRole


DeliveryChannel = LinkChannel | RoleChannel


def channel_key(channel: DeliveryChannel) -> str:
    """A stable identity per destination, for deduping a form that names one chat twice."""
    if channel.kind == "link":
        return f"link:{channel.link_id}"
    return f"role:{channel.platform}:{channel.role}"


class DeliveryConfig(BaseModel):
    """What to send, where, and under which condition."""

    model_config = ConfigDict(extra="forbid")

    channels: list[DeliveryChannel] = Field(default_factory=list, max_length=20)
    formats: list[DeliveryFormat] = Field(default_factory=list, max_length=3)
    send_on: SendOn = "both"
    # 0–23 in the report's own timezone; only used by the failure digest (`report_delivery.py`).
    send_hour: int | None = Field(default=None, ge=0, le=23)
    digest_on_failure: bool = True
    sms_to_admins: bool = False

    @model_validator(mode="after")
    def validate_channels_and_formats(self) -> DeliveryConfig:
        seen: set[str] = set()
        deduped: list[DeliveryChannel] = []
        for channel in self.channels:
            key = channel_key(channel)
            if key in seen:
                continue
            seen.add(key)
            deduped.append(channel)
        self.channels = deduped
        # A delivery that names a channel but no format would stage rows with nothing to send.
        if self.channels and not self.formats:
            raise ValueError("a delivery that names a channel must also name a format")
        self.formats = sorted(set(self.formats), key=self.formats.index)
        return self

    @property
    def active(self) -> bool:
        """Whether this run has anything to deliver. An empty dict (the column default) is off."""
        return bool(self.channels and self.formats)

    def wants_success(self) -> bool:
        return self.active and self.send_on in ("success", "both")

    def wants_failure(self) -> bool:
        return self.active and self.digest_on_failure and self.send_on in ("error", "both")

    @classmethod
    def parse(cls, raw: Any) -> DeliveryConfig:
        """A saved document, or an empty config when the column is `{}` or unreadable.

        Never raises: a report whose delivery JSON was written by an older version must still run
        and deliver nothing, rather than fail generation and retry forever.
        """
        if not isinstance(raw, dict) or not raw:
            return cls()
        try:
            return cls.model_validate(raw)
        except ValueError:
            return cls()
