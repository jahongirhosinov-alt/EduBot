from __future__ import annotations

import logging

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, ErrorEvent, Message

from config import COURSES_BY_BUTTON, COURSES_BY_KEY, TIME_GROUPS_BY_KEY, Settings
from database import Database
from keyboards import (
    ContactCallback,
    GroupSelectCallback,
    NavCallback,
    contact_keyboard,
    groups_keyboard,
    main_menu_keyboard,
    phone_back_keyboard,
)
from texts import (
    GENERIC_ERROR_TEXT,
    HELP_TEXT,
    INVALID_SELECTION_TEXT,
    MAIN_MENU_TEXT,
    UNKNOWN_MESSAGE_TEXT,
    WELCOME_TEXT,
    course_selected_text,
    phone_contact_text,
    selection_summary_text,
)

logger = logging.getLogger(__name__)
router = Router(name="edubot")


async def _safe_edit_message(
    callback: CallbackQuery,
    text: str,
    reply_markup,
) -> None:
    """Inline xabarni xavfsiz tahrirlash; o'zgarmagan yoki o'chirilgan bo'lsa xato bermaydi."""
    if not isinstance(callback.message, Message):
        return
    try:
        await callback.message.edit_text(text=text, reply_markup=reply_markup)
    except TelegramBadRequest as exc:
        if "message is not modified" in str(exc).lower():
            return
        logger.warning("Xabarni tahrirlash imkoni bo‘lmadi, yangi xabar yuborilmoqda: %s", exc)
        await callback.message.answer(text=text, reply_markup=reply_markup)


@router.message(CommandStart())
async def cmd_start(message: Message, db: Database) -> None:
    if message.from_user is not None:
        await db.upsert_user(
            user_id=message.from_user.id,
            full_name=message.from_user.full_name,
            username=message.from_user.username,
        )
    await message.answer(WELCOME_TEXT, reply_markup=main_menu_keyboard())


@router.message(Command("menu"))
async def cmd_menu(message: Message) -> None:
    await message.answer(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(HELP_TEXT, reply_markup=main_menu_keyboard())


@router.message(F.text.in_(COURSES_BY_BUTTON.keys()))
async def handle_course_selection(message: Message, db: Database) -> None:
    if message.text is None:
        return
    course = COURSES_BY_BUTTON.get(message.text)
    if course is None:
        await message.answer(INVALID_SELECTION_TEXT, reply_markup=main_menu_keyboard())
        return

    if message.from_user is not None:
        await db.upsert_user(
            user_id=message.from_user.id,
            full_name=message.from_user.full_name,
            username=message.from_user.username,
        )

    await message.answer(
        text=course_selected_text(course),
        reply_markup=groups_keyboard(course.key),
    )


@router.callback_query(GroupSelectCallback.filter())
async def handle_group_selection(
    callback: CallbackQuery,
    callback_data: GroupSelectCallback,
    settings: Settings,
    db: Database,
) -> None:
    course = COURSES_BY_KEY.get(callback_data.course_key)
    group = TIME_GROUPS_BY_KEY.get(callback_data.group_key)
    if course is None or group is None:
        await callback.answer(INVALID_SELECTION_TEXT, show_alert=True)
        if isinstance(callback.message, Message):
            await callback.message.answer(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())
        return

    await db.save_selection(
        user_id=callback.from_user.id,
        full_name=callback.from_user.full_name,
        username=callback.from_user.username,
        course_key=course.key,
        course_title=course.title,
        group_key=group.key,
        group_label=group.label,
        time_range=group.time_range,
        duration_hours=settings.lesson_duration_hours,
    )

    text = selection_summary_text(
        course=course,
        group=group,
        duration_hours=settings.lesson_duration_hours,
    )
    markup = contact_keyboard(settings=settings, course=course, group=group)
    await _safe_edit_message(callback, text=text, reply_markup=markup)
    await callback.answer()


@router.callback_query(ContactCallback.filter(F.action == "phone"))
async def handle_phone_contact(
    callback: CallbackQuery,
    callback_data: ContactCallback,
    settings: Settings,
) -> None:
    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    course = COURSES_BY_KEY.get(callback_data.course_key)
    group = TIME_GROUPS_BY_KEY.get(callback_data.group_key)

    try:
        await callback.message.answer_contact(
            phone_number=settings.admin_phone,
            first_name=settings.admin_name,
        )
    except TelegramBadRequest as exc:
        logger.warning("Kontakt kartochkasini yuborishda xatolik: %s", exc)

    await callback.message.answer(
        text=phone_contact_text(settings=settings, course=course, group=group),
        reply_markup=phone_back_keyboard(course_key=course.key if course else ""),
    )


@router.callback_query(NavCallback.filter(F.action == "groups"))
async def handle_back_to_groups(
    callback: CallbackQuery,
    callback_data: NavCallback,
) -> None:
    course = COURSES_BY_KEY.get(callback_data.course_key)
    if course is None:
        await callback.answer(INVALID_SELECTION_TEXT, show_alert=True)
        if isinstance(callback.message, Message):
            await callback.message.answer(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())
        return

    await _safe_edit_message(
        callback,
        text=course_selected_text(course),
        reply_markup=groups_keyboard(course.key),
    )
    await callback.answer()


@router.callback_query(NavCallback.filter(F.action == "main_menu"))
async def handle_back_to_main_menu(callback: CallbackQuery) -> None:
    await callback.answer()
    if not isinstance(callback.message, Message):
        return

    try:
        await callback.message.delete()
    except TelegramBadRequest:
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
        except TelegramBadRequest:
            pass

    await callback.message.answer(MAIN_MENU_TEXT, reply_markup=main_menu_keyboard())


@router.callback_query()
async def handle_unknown_callback(callback: CallbackQuery) -> None:
    """Eskirgan yoki noma'lum inline tugmalar bosilganda bot buzilmaydi."""
    logger.info("Noma'lum callback qabul qilindi: %s", callback.data)
    await callback.answer(
        "Bu tugma eskirgan. Iltimos, /start buyrug‘i orqali qayta boshlang.",
        show_alert=True,
    )


@router.message()
async def handle_unknown_message(message: Message) -> None:
    """Kutilmagan matn, stiker, rasm yoki boshqa xabarlar uchun xavfsiz javob."""
    await message.answer(UNKNOWN_MESSAGE_TEXT, reply_markup=main_menu_keyboard())


@router.error()
async def global_error_handler(event: ErrorEvent) -> bool:
    logger.exception("Bot ishlashida kutilmagan xatolik yuz berdi: %s", event.exception)
    update = event.update
    try:
        if update.message is not None:
            await update.message.answer(GENERIC_ERROR_TEXT, reply_markup=main_menu_keyboard())
        elif update.callback_query is not None:
            await update.callback_query.answer(
                "Texnik xatolik yuz berdi. Qayta urinib ko‘ring.",
                show_alert=True,
            )
    except Exception:
        logger.exception("Foydalanuvchiga xato xabarini yuborishda ham muammo yuz berdi.")
    return True
