from __future__ import annotations

from html import escape

from config import Course, Settings, TimeGroup

WELCOME_TEXT = (
    "Assalomu alaykum! O‘quv markazimizning rasmiy botiga xush kelibsiz.\n\n"
    "O‘zingizga kerakli kursni tanlang."
)

MAIN_MENU_TEXT = "O‘zingizga kerakli kursni tanlang."

HELP_TEXT = (
    "ℹ️ <b>Botdan foydalanish bo‘yicha yordam:</b>\n\n"
    "1. Asosiy menyudan o‘zingizga kerakli kursni tanlang.\n"
    "2. Qulay dars vaqtini (guruhni) belgilang.\n"
    "3. O‘quv markazi rahbari bilan telefon yoki Telegram orqali bog‘laning.\n\n"
    "Bosh menyuga qaytish uchun /start buyrug‘ini bosing."
)

UNKNOWN_MESSAGE_TEXT = (
    "Kechirasiz, bu xabarni tushunmadim.\n\n"
    "Iltimos, quyidagi tugmalardan birini tanlang yoki /start buyrug‘ini bosing."
)

INVALID_SELECTION_TEXT = (
    "Tanlangan kurs yoki guruh topilmadi. Iltimos, qaytadan tanlang."
)

GENERIC_ERROR_TEXT = (
    "Kechirasiz, texnik xatolik yuz berdi. Iltimos, bir ozdan so‘ng qayta urinib ko‘ring "
    "yoki /start buyrug‘ini bosing."
)


def course_selected_text(course: Course) -> str:
    return (
        f"{course.emoji} <b>{escape(course.title)} kursi</b>\n\n"
        "Darslarimiz uchun o‘zingizga qulay vaqtni tanlang."
    )


def selection_summary_text(
    course: Course,
    group: TimeGroup,
    duration_hours: int,
) -> str:
    return (
        "✅ Siz quyidagi kursni tanladingiz:\n\n"
        f"Kurs: {escape(course.title)}\n"
        f"Guruh: {escape(group.label)}\n"
        f"Vaqt: {escape(group.time_range)}\n"
        f"Davomiyligi: {duration_hours} soat\n\n"
        "Kursga yozilish va qo‘shimcha ma'lumot olish uchun o‘quv markazimiz rahbari bilan bog‘laning."
    )


def telegram_prefill_message(
    course: Course,
    group: TimeGroup,
    duration_hours: int,
) -> str:
    return (
        "Assalomu alaykum! Men quyidagi kursga yozilmoqchiman:\n"
        f"Kurs: {course.title}\n"
        f"Guruh: {group.label}\n"
        f"Vaqt: {group.time_range}\n"
        f"Davomiyligi: {duration_hours} soat"
    )


def phone_contact_text(
    settings: Settings,
    course: Course | None = None,
    group: TimeGroup | None = None,
) -> str:
    lines = [
        f"📞 <b>{escape(settings.admin_name)} bilan bog‘lanish:</b>",
        "",
        f"Telefon: <b>{escape(settings.formatted_phone)}</b>",
    ]
    if course and group:
        lines.append(
            f"Tanlangan kurs: {escape(course.title)} ({escape(group.label)}, {escape(group.time_range)})"
        )
    lines.extend(["", "Qo‘ng‘iroq qilish uchun raqam yoki kontakt kartochkasi ustiga bosing."])
    return "\n".join(lines)
