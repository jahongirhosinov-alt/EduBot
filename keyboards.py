from __future__ import annotations

from aiogram.filters.callback_data import CallbackData
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from config import COURSES, TIME_GROUPS, Course, Settings, TimeGroup
from texts import telegram_prefill_message


class GroupSelectCallback(CallbackData, prefix="grp"):
    course_key: str
    group_key: str


class NavCallback(CallbackData, prefix="nav"):
    action: str  # "main_menu" | "groups"
    course_key: str = ""


class ContactCallback(CallbackData, prefix="cnt"):
    action: str  # "phone"
    course_key: str = ""
    group_key: str = ""


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Asosiy menyu: 4 ta kurs 2x2 ko‘rinishda."""
    builder = ReplyKeyboardBuilder()
    for course in COURSES:
        builder.add(KeyboardButton(text=course.button_text))
    builder.adjust(2)
    return builder.as_markup(
        resize_keyboard=True,
        input_field_placeholder="Kursni tanlang...",
    )


def groups_keyboard(course_key: str) -> InlineKeyboardMarkup:
    """Tanlangan kurs uchun dars vaqtlari va Orqaga tugmasi."""
    builder = InlineKeyboardBuilder()
    for group in TIME_GROUPS:
        builder.row(
            InlineKeyboardButton(
                text=group.button_text,
                callback_data=GroupSelectCallback(
                    course_key=course_key,
                    group_key=group.key,
                ).pack(),
            )
        )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Orqaga",
            callback_data=NavCallback(action="main_menu").pack(),
        )
    )
    return builder.as_markup()


def contact_keyboard(
    *,
    settings: Settings,
    course: Course,
    group: TimeGroup,
) -> InlineKeyboardMarkup:
    """Tanlov xulosasi ostidagi murojaat va navigatsiya tugmalari."""
    prefill = telegram_prefill_message(
        course=course,
        group=group,
        duration_hours=settings.lesson_duration_hours,
    )
    telegram_url = settings.build_telegram_url(prefill)

    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="📞 Telefon qilish",
            callback_data=ContactCallback(
                action="phone",
                course_key=course.key,
                group_key=group.key,
            ).pack(),
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="💬 Telegram orqali murojaat qilish",
            url=telegram_url,
        )
    )
    builder.row(
        InlineKeyboardButton(
            text="🔙 Orqaga",
            callback_data=NavCallback(action="groups", course_key=course.key).pack(),
        ),
        InlineKeyboardButton(
            text="🏠 Bosh menyu",
            callback_data=NavCallback(action="main_menu").pack(),
        ),
    )
    return builder.as_markup()


def phone_back_keyboard(course_key: str = "") -> InlineKeyboardMarkup:
    """Telefon raqami yuborilgandan keyin orqaga qaytish tugmalari."""
    builder = InlineKeyboardBuilder()
    buttons: list[InlineKeyboardButton] = []
    if course_key:
        buttons.append(
            InlineKeyboardButton(
                text="🔙 Orqaga",
                callback_data=NavCallback(action="groups", course_key=course_key).pack(),
            )
        )
    buttons.append(
        InlineKeyboardButton(
            text="🏠 Bosh menyu",
            callback_data=NavCallback(action="main_menu").pack(),
        )
    )
    builder.row(*buttons)
    return builder.as_markup()
