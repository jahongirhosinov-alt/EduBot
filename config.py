from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent


@dataclass(frozen=True, slots=True)
class Course:
    key: str
    title: str
    emoji: str

    @property
    def button_text(self) -> str:
        return f"{self.emoji} {self.title}"


@dataclass(frozen=True, slots=True)
class TimeGroup:
    key: str
    label: str
    emoji: str
    time_range: str

    @property
    def button_text(self) -> str:
        return f"{self.emoji} {self.label} guruh"


COURSES: tuple[Course, ...] = (
    Course(key="english", title="Ingliz tili", emoji="🇬🇧"),
    Course(key="russian", title="Rus tili", emoji="🇷🇺"),
    Course(key="programming", title="Dasturlash", emoji="💻"),
    Course(key="math", title="Matematika", emoji="📐"),
)

# Dars vaqtlarini shu yerdan osongina o'zgartirishingiz mumkin.
TIME_GROUPS: tuple[TimeGroup, ...] = (
    TimeGroup(key="morning", label="Ertalabki", emoji="🌅", time_range="08:00–10:00"),
    TimeGroup(key="noon", label="Tushki", emoji="☀️", time_range="11:00–13:00"),
    TimeGroup(key="afternoon", label="Peshindan keyingi", emoji="🌇", time_range="14:00–16:00"),
)

COURSES_BY_KEY: dict[str, Course] = {course.key: course for course in COURSES}
COURSES_BY_BUTTON: dict[str, Course] = {course.button_text: course for course in COURSES}
TIME_GROUPS_BY_KEY: dict[str, TimeGroup] = {group.key: group for group in TIME_GROUPS}

PLACEHOLDER_TOKENS = {
    "",
    "YOUR_TELEGRAM_BOT_TOKEN_HERE",
    "your_bot_token_here",
}


@dataclass(frozen=True, slots=True)
class Settings:
    bot_token: str
    admin_name: str
    admin_phone: str
    admin_telegram_username: str
    db_path: Path
    lesson_duration_hours: int

    @property
    def formatted_phone(self) -> str:
        """Telefon raqamini o‘qishga qulay formatda qaytaradi."""
        digits = "".join(ch for ch in self.admin_phone if ch.isdigit())
        if len(digits) == 12 and digits.startswith("998"):
            return f"+{digits[:3]} {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:12]}"
        return self.admin_phone

    def build_telegram_url(self, prefill_text: str) -> str:
        """Tayyor xabar bilan Telegram chat havolasini yaratadi."""
        username = self.admin_telegram_username.lstrip("@").strip()
        encoded_text = quote(prefill_text)
        return f"https://t.me/{username}?text={encoded_text}"


def load_settings(*, require_token: bool = True, env_file: Path | None = None) -> Settings:
    load_dotenv(dotenv_path=env_file or (BASE_DIR / ".env"))

    bot_token = os.getenv("BOT_TOKEN", "").strip()
    if require_token and bot_token in PLACEHOLDER_TOKENS:
        raise ValueError(
            "BOT_TOKEN topilmadi yoki placeholder qiymatda qolgan. "
            "Iltimos, .env fayliga BotFather dan olingan haqiqiy tokenni kiriting."
        )

    admin_name = os.getenv("ADMIN_NAME", "O'quv markazi rahbari").strip() or "O'quv markazi rahbari"
    admin_phone = os.getenv("ADMIN_PHONE", "+998901234567").strip() or "+998901234567"
    admin_username = os.getenv("ADMIN_TELEGRAM_USERNAME", "edu_center_admin").lstrip("@").strip()
    if not admin_username:
        admin_username = "edu_center_admin"

    raw_db_path = os.getenv("DB_PATH", "edubot.db").strip() or "edubot.db"
    db_path = Path(raw_db_path)
    if not db_path.is_absolute():
        db_path = BASE_DIR / db_path

    raw_duration = os.getenv("LESSON_DURATION_HOURS", "2").strip()
    try:
        lesson_duration_hours = int(raw_duration)
        if lesson_duration_hours <= 0:
            raise ValueError
    except ValueError as exc:
        raise ValueError("LESSON_DURATION_HOURS musbat butun son bo‘lishi kerak.") from exc

    return Settings(
        bot_token=bot_token,
        admin_name=admin_name,
        admin_phone=admin_phone,
        admin_telegram_username=admin_username,
        db_path=db_path,
        lesson_duration_hours=lesson_duration_hours,
    )
