"""Editable public site pages (about, contact, legal): defaults, validation and storage keys.

Content is plain text only (no HTML) and stored as one JSON document per page in
``platform_settings``. A missing or unreadable document falls back to the built-in default, so a
public page never renders empty.
"""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

PageSlug = Literal[
    "about", "contact", "terms", "privacy", "cancellation", "landing_video", "auth_aside"
]
PAGE_SLUGS: tuple[str, ...] = (
    "about",
    "contact",
    "terms",
    "privacy",
    "cancellation",
    "landing_video",
    "auth_aside",
)
SETTING_KEY_PREFIX = "site_page_"

_LINK_RE = re.compile(r"^(/[^\s/][^\s]*|/|https://[^\s]+|tel:[+0-9]{5,20}|mailto:[^\s@]+@[^\s@]+)$")


def setting_key(slug: str) -> str:
    return f"{SETTING_KEY_PREFIX}{slug}"


def _text(max_length: int) -> Any:
    return Field(default="", max_length=max_length)


def _check_link(value: str) -> str:
    value = value.strip()
    if value and not _LINK_RE.match(value):
        raise ValueError("link must be an internal path, https://, tel: or mailto: address")
    return value


class _Model(BaseModel):
    model_config = ConfigDict(extra="ignore", str_strip_whitespace=True)


class TitledText(_Model):
    title: str = _text(120)
    text: str = _text(1200)


SiteIcon = Literal[
    "",
    "brain",
    "chart",
    "clock",
    "headset",
    "layers",
    "lock",
    "message",
    "phone",
    "pulse",
    "shield",
    "spark",
    "target",
    "tasks",
    "trend",
    "users",
]


class ValueItem(TitledText):
    icon: SiteIcon = ""


class AboutContent(_Model):
    hero_title: str = _text(200)
    hero_text: str = _text(1200)
    story_title: str = _text(200)
    story_paragraphs: list[str] = Field(default_factory=list, max_length=6)
    values_title: str = _text(200)
    values: list[ValueItem] = Field(default_factory=list, max_length=6)
    outcome_title: str = _text(200)
    outcome_text: str = _text(600)
    outcome_button: str = _text(80)
    outcome_link: str = _text(300)

    @field_validator("story_paragraphs")
    @classmethod
    def _paragraph_length(cls, value: list[str]) -> list[str]:
        if any(len(item) > 2000 for item in value):
            raise ValueError("a paragraph is longer than 2000 characters")
        return value

    @field_validator("outcome_link")
    @classmethod
    def _link(cls, value: str) -> str:
        return _check_link(value)


class ContactMethod(_Model):
    icon: Literal["sales", "mail", "clock", "phone", "location", "chat"] = "chat"
    label: str = _text(80)
    value: str = _text(200)
    href: str = _text(300)

    @field_validator("href")
    @classmethod
    def _link(cls, value: str) -> str:
        return _check_link(value)


class ContactContent(_Model):
    hero_title: str = _text(200)
    hero_text: str = _text(1200)
    aside_title: str = _text(120)
    methods: list[ContactMethod] = Field(default_factory=list, max_length=6)
    form_title: str = _text(160)
    form_message_placeholder: str = _text(300)
    form_submit: str = _text(60)
    form_success: str = _text(300)


class LegalSection(_Model):
    title: str = _text(160)
    body: str = _text(8000)


class LegalContent(_Model):
    title: str = _text(160)
    intro: str = _text(1200)
    updated_label: str = _text(80)
    sections: list[LegalSection] = Field(default_factory=list, max_length=40)


_MEDIA_ID_RE = re.compile(r"^$|^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$")


def _check_media_id(value: str) -> str:
    value = value.strip().lower()
    if not _MEDIA_ID_RE.match(value):
        raise ValueError("must be the id of an uploaded media file or empty")
    return value


class StoryQuestion(_Model):
    """One clickable question of the landing story panel and the video that answers it.

    ``children`` lets a question carry follow-up questions (up to three levels deep
    overall), so the story is not limited to a single flat list.
    """

    question: str = _text(120)
    video_media_id: str = _text(36)
    children: list[StoryQuestion] = Field(default_factory=list, max_length=8)

    @field_validator("video_media_id")
    @classmethod
    def _media_id(cls, value: str) -> str:
        return _check_media_id(value)

    @model_validator(mode="after")
    def _complete(self) -> StoryQuestion:
        if not self.question or not self.video_media_id:
            raise ValueError("a question needs both its text and its answer video")
        return self


class IntroStep(_Model):
    """One step (video) of the multi-step intro video of the landing story panel."""

    title: str = _text(80)
    video_media_id: str = _text(36)

    @field_validator("video_media_id")
    @classmethod
    def _media_id(cls, value: str) -> str:
        return _check_media_id(value)

    @model_validator(mode="after")
    def _complete(self) -> IntroStep:
        if self.video_media_id and not self.title:
            # title is optional; an empty title is fine
            pass
        if self.title and not self.video_media_id:
            raise ValueError("an intro step needs its video")
        return self


_PHONE_RE = re.compile(r"^[+0-9\u06f0-\u06f9\s-]{0,24}$")


class LandingVideoContent(_Model):
    """The landing "why Sedasanj?" story: button, intro video, questions and closing action.

    ``intro_steps`` allows the intro video to be split into several steps; when it is
    empty the legacy single ``video_media_id`` is used. ``StoryQuestion.children``
    allows nested (up to three levels deep) follow-up questions.
    """

    title: str = _text(60)
    avatar_media_id: str = _text(36)
    video_media_id: str = _text(36)
    intro_steps: list[IntroStep] = Field(default_factory=list, max_length=8)
    play_caption: str = Field(default="نیاز به راهنمایی دارین؟", max_length=40)
    autoplay: bool = True
    panel_position: Literal["start", "end"] = "start"
    questions: list[StoryQuestion] = Field(default_factory=list, max_length=8)
    cta_button_text: str = _text(60)
    cta_button_link: str = _text(300)
    cta_phone_label: str = _text(60)
    cta_phone: str = _text(24)

    @field_validator("avatar_media_id", "video_media_id")
    @classmethod
    def _media_id(cls, value: str) -> str:
        return _check_media_id(value)

    @field_validator("cta_button_link")
    @classmethod
    def _link(cls, value: str) -> str:
        return _check_link(value)

    @field_validator("cta_phone")
    @classmethod
    def _phone(cls, value: str) -> str:
        if not _PHONE_RE.match(value):
            raise ValueError("phone may contain only digits, +, spaces and dashes")
        return value

    @model_validator(mode="after")
    def _normalize_and_validate(self) -> LandingVideoContent:
        # Keep the legacy single-video field in sync with the new step list so old
        # clients and stored documents keep working.
        if not self.intro_steps and self.video_media_id:
            self.intro_steps = [IntroStep(title="", video_media_id=self.video_media_id)]
        if self.intro_steps and not self.video_media_id:
            self.video_media_id = self.intro_steps[0].video_media_id

        # Enforce a maximum nesting depth of three levels for the question tree.
        def _depth(question: StoryQuestion, level: int) -> int:
            if level > 3:
                raise ValueError("questions may be nested at most three levels deep")
            child_depth = 0
            for child in question.children:
                child_depth = max(child_depth, _depth(child, level + 1))
            return max(level, child_depth)

        for question in self.questions:
            _depth(question, 1)

        # Guard against an excessively large tree.
        def _count(question: StoryQuestion) -> int:
            return 1 + sum(_count(child) for child in question.children)

        total = sum(_count(question) for question in self.questions)
        if total > 64:
            raise ValueError("too many questions in the story tree")
        return self


class AuthAsideMessage(_Model):
    text: str = Field(min_length=1, max_length=200)
    cta_text: str = _text(60)
    cta_link: str = _text(300)

    @field_validator("cta_link")
    @classmethod
    def _link(cls, value: str) -> str:
        return _check_link(value)

    @model_validator(mode="after")
    def _cta_complete(self) -> AuthAsideMessage:
        if bool(self.cta_text) != bool(self.cta_link):
            raise ValueError("cta_text and cta_link must be filled together or both left empty")
        return self


class AuthAsideContent(_Model):
    """Rotating typed messages on the decorative panel of the sign-in and sign-up pages."""

    messages: list[AuthAsideMessage] = Field(min_length=1, max_length=8)
    type_speed_ms: int = Field(default=55, ge=20, le=200)
    hold_seconds: int = Field(default=4, ge=1, le=30)


_MODELS: dict[str, type[BaseModel]] = {
    "about": AboutContent,
    "contact": ContactContent,
    "terms": LegalContent,
    "privacy": LegalContent,
    "cancellation": LegalContent,
    "landing_video": LandingVideoContent,
    "auth_aside": AuthAsideContent,
}

_ABOUT_DEFAULT: dict[str, Any] = {
    "hero_title": "برای شنیدن آنچه\n**میان هزاران تماس** پنهان می‌ماند.",
    "hero_text": (
        "صداسنج برای تبدیل مکالمات روزمره مرکز تماس به دانشی ساخته شده که مدیران بتوانند با آن "
        "کیفیت را بسنجند، مسئله‌ها را زودتر ببینند و تصمیم‌های دقیق‌تری بگیرند."
    ),
    "story_title": "فاصله میان شنیدن\nو واقعاً فهمیدن",
    "story_paragraphs": [
        (
            "در یک مرکز تماس، اطلاعات ارزشمند اغلب میان ساعت‌ها فایل صوتی گم می‌شوند. بررسی "
            "دستی تنها بخش کوچکی از تماس‌ها را پوشش می‌دهد و تصویر نهایی معمولاً دیر، ناقص و "
            "وابسته به برداشت فردی است."
        ),
        (
            "صداسنج این فاصله را با پردازش خودکار مکالمه فارسی، تحلیل محتوا و لحن، ارزیابی "
            "عملکرد، استخراج اقدام‌های بعدی و دستیار هوشمند سازمان کوتاه می‌کند."
        ),
    ],
    "values_title": "محصولی دقیق، انسانی و قابل اعتماد",
    "values": [
        {
            "icon": "target",
            "title": "فهم دقیق، نه حدس",
            "text": (
                "تصمیم خوب از داده‌ای شروع می‌شود که شفاف، قابل پیگیری و متصل به مکالمه واقعی باشد."
            ),
        },
        {
            "icon": "users",
            "title": "فناوری در خدمت انسان",
            "text": (
                "هوش مصنوعی باید زمان تیم را آزاد کند و در نهایت به تجربه بهتر مشتری و "
                "اپراتور برسد."
            ),
        },
        {
            "icon": "shield",
            "title": "اعتماد در تمام مسیر",
            "text": (
                "حریم داده، کنترل دسترسی و پاسخ‌گویی روشن، بخشی از محصول‌اند؛ نه گزینه‌ای برای بعد."
            ),
        },
    ],
    "outcome_title": "هر تماس باید به یک\nفرصت برای بهترشدن تبدیل شود.",
    "outcome_text": (
        "اگر می‌خواهید تصویر دقیق‌تری از صدای مشتریان و عملکرد تیم خود داشته باشید، با ما "
        "گفت‌وگو کنید."
    ),
    "outcome_button": "گفت‌وگو با تیم صداسنج",
    "outcome_link": "/contact",
}

_CONTACT_DEFAULT: dict[str, Any] = {
    "hero_title": "برای یک تصمیم دقیق‌تر،\n**گفت‌وگو را شروع کنیم.**",
    "hero_text": (
        "برای دریافت دمو، انتخاب پلن مناسب یا بررسی نحوه اتصال صداسنج به مرکز تماس شما، پیام "
        "بگذارید."
    ),
    "aside_title": "کنار شما هستیم.",
    "methods": [
        {
            "icon": "sales",
            "label": "فروش و درخواست دمو",
            "value": "فرم مشاوره همین صفحه",
            "href": "",
        },
        {
            "icon": "mail",
            "label": "پشتیبانی مشتریان",
            "value": "از داخل پنل سازمانی",
            "href": "/login",
        },
        {
            "icon": "clock",
            "label": "زمان پاسخ‌گویی",
            "value": "شنبه تا چهارشنبه، ۹ تا ۱۷",
            "href": "",
        },
    ],
    "form_title": "کمی از نیازتان برای ما بگویید.",
    "form_message_placeholder": (
        "درباره تعداد اپراتورها، حجم تماس یا نوع اتصال مورد نیاز بنویسید."
    ),
    "form_submit": "ثبت درخواست",
    "form_success": "درخواست شما ثبت شد؛ همکاران ما پیگیری می‌کنند.",
}

_LEGAL_INTRO = (
    "متن نهایی این سند پیش از فعال‌سازی پرداخت زنده توسط کسب‌وکار بازبینی و تأیید خواهد شد."
)


def _legal_default(title: str) -> dict[str, Any]:
    return {
        "title": title,
        "intro": _LEGAL_INTRO,
        "updated_label": "",
        "sections": [],
    }


_AUTH_ASIDE_DEFAULT: dict[str, Any] = {
    "messages": [
        {"text": "هر تماس، یک فرصت برای شنیده‌شدن", "cta_text": "", "cta_link": ""},
        {
            "text": "همه تماس‌ها را بشنوید، نه فقط چند نمونه را.",
            "cta_text": "شروع دموی رایگان",
            "cta_link": "/signup?plan=demo",
        },
        {
            "text": "پرسش‌هایتان را بپرسید؛ تیم صداسنج کنار شماست.",
            "cta_text": "تماس با ما",
            "cta_link": "/contact",
        },
    ],
    "type_speed_ms": 55,
    "hold_seconds": 4,
}

DEFAULTS: dict[str, dict[str, Any]] = {
    "about": _ABOUT_DEFAULT,
    "contact": _CONTACT_DEFAULT,
    "terms": _legal_default("قوانین استفاده"),
    "privacy": _legal_default("حریم خصوصی"),
    "cancellation": _legal_default("سیاست لغو اشتراک"),
    "auth_aside": _AUTH_ASIDE_DEFAULT,
    "landing_video": {
        "title": "چرا صداسنج؟",
        "avatar_media_id": "",
        "video_media_id": "",
        "play_caption": "نیاز به راهنمایی دارین؟",
        "autoplay": True,
        "panel_position": "start",
        "questions": [],
        "cta_button_text": "ثبت درخواست مشاوره",
        "cta_button_link": "/contact",
        "cta_phone_label": "",
        "cta_phone": "",
    },
}


def validate_content(slug: str, raw: Any) -> dict[str, Any]:
    """Canonical content for ``slug``; raises ``pydantic.ValidationError`` on bad input."""
    model = _MODELS[slug]
    return model.model_validate(raw).model_dump()


def default_content(slug: str) -> dict[str, Any]:
    return validate_content(slug, DEFAULTS[slug])


def load_content(slug: str, stored: str | None) -> tuple[dict[str, Any], bool]:
    """Stored JSON (or default) and whether the default was used."""
    if stored:
        try:
            return validate_content(slug, json.loads(stored)), False
        except ValueError:  # includes pydantic.ValidationError
            pass
    return default_content(slug), True


def dump_content(content: dict[str, Any]) -> str:
    return json.dumps(content, ensure_ascii=False, separators=(",", ":"))
