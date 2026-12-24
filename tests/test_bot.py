from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from aiogram import Dispatcher
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendContact, SendMessage
from aiogram.types import CallbackQuery, Chat, Message, Update, User

from config import (
    COURSES,
    COURSES_BY_KEY,
    TIME_GROUPS,
    TIME_GROUPS_BY_KEY,
    Settings,
    load_settings,
)
from database import Database
from handlers import (
    cmd_start,
    global_error_handler,
    handle_back_to_groups,
    handle_back_to_main_menu,
    handle_course_selection,
    handle_group_selection,
    handle_phone_contact,
    handle_unknown_callback,
    handle_unknown_message,
    router,
)
from keyboards import (
    ContactCallback,
    GroupSelectCallback,
    NavCallback,
    contact_keyboard,
    groups_keyboard,
    main_menu_keyboard,
)
from texts import UNKNOWN_MESSAGE_TEXT, WELCOME_TEXT, course_selected_text, selection_summary_text


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(
        bot_token="123456:TEST_TOKEN",
        admin_name="O'quv markazi rahbari",
        admin_phone="+998901234567",
        admin_telegram_username="@edu_center_admin",
        db_path=tmp_path / "test_edubot.db",
        lesson_duration_hours=2,
    )


@pytest.fixture
async def db(settings: Settings) -> Database:
    database = Database(settings.db_path)
    await database.init()
    return database


def _make_user(user_id: int = 1001, full_name: str = "Ali Valiyev", username: str = "alivaliyev"):
    return SimpleNamespace(id=user_id, full_name=full_name, username=username)


def _make_message(text: str | None = "/start", user_id: int = 1001):
    msg = AsyncMock(spec=Message)
    msg.text = text
    msg.from_user = _make_user(user_id=user_id)
    msg.answer = AsyncMock()
    msg.answer_contact = AsyncMock()
    msg.edit_text = AsyncMock()
    msg.edit_reply_markup = AsyncMock()
    msg.delete = AsyncMock()
    return msg


def _make_callback(data: str, user_id: int = 1001):
    cb = AsyncMock(spec=CallbackQuery)
    cb.data = data
    cb.from_user = _make_user(user_id=user_id)
    cb.message = _make_message(text="placeholder", user_id=user_id)
    cb.answer = AsyncMock()
    return cb


def test_load_settings_rejects_placeholder_token(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN_HERE\n"
        "ADMIN_PHONE=+998901234567\n"
        "ADMIN_TELEGRAM_USERNAME=test_admin\n",
        encoding="utf-8",
    )
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    with pytest.raises(ValueError, match="BOT_TOKEN"):
        load_settings(require_token=True, env_file=env_file)


def test_settings_formatting_and_url(settings: Settings):
    assert settings.formatted_phone == "+998 90 123 45 67"
    url = settings.build_telegram_url("Assalomu alaykum! Ingliz tili")
    assert url.startswith("https://t.me/edu_center_admin?text=")
    assert "Ingliz%20tili" in url


def test_courses_and_time_groups_config():
    assert [c.button_text for c in COURSES] == [
        "🇬🇧 Ingliz tili",
        "🇷🇺 Rus tili",
        "💻 Dasturlash",
        "📐 Matematika",
    ]
    assert [(g.button_text, g.time_range) for g in TIME_GROUPS] == [
        ("🌅 Ertalabki guruh", "08:00–10:00"),
        ("☀️ Tushki guruh", "11:00–13:00"),
        ("🌇 Peshindan keyingi guruh", "14:00–16:00"),
    ]


def test_keyboards_structure_and_callback_size(settings: Settings):
    main_kb = main_menu_keyboard()
    assert len(main_kb.keyboard) == 2
    assert [b.text for row in main_kb.keyboard for b in row] == [c.button_text for c in COURSES]

    for course in COURSES:
        grp_kb = groups_keyboard(course.key)
        flat = [b for row in grp_kb.inline_keyboard for b in row]
        assert [b.text for b in flat] == [
            "🌅 Ertalabki guruh",
            "☀️ Tushki guruh",
            "🌇 Peshindan keyingi guruh",
            "🔙 Orqaga",
        ]
        for btn in flat:
            assert btn.callback_data is not None
            assert len(btn.callback_data.encode("utf-8")) <= 64

        for group in TIME_GROUPS:
            cnt_kb = contact_keyboard(settings=settings, course=course, group=group)
            cnt_buttons = [b for row in cnt_kb.inline_keyboard for b in row]
            texts = [b.text for b in cnt_buttons]
            assert "📞 Telefon qilish" in texts
            assert "💬 Telegram orqali murojaat qilish" in texts
            assert "🔙 Orqaga" in texts
            # Telegram URL tugmasida tel: bo'lmasligi kerak
            for btn in cnt_buttons:
                if btn.url:
                    assert btn.url.startswith("https://t.me/")
                if btn.callback_data:
                    assert len(btn.callback_data.encode("utf-8")) <= 64


async def test_database_persists_across_restart(settings: Settings, db: Database):
    await db.save_selection(
        user_id=77,
        full_name="Madina",
        username="madina_uz",
        course_key="english",
        course_title="Ingliz tili",
        group_key="morning",
        group_label="Ertalabki",
        time_range="08:00–10:00",
        duration_hours=2,
    )

    # Bot qayta ishga tushganini simulyatsiya qilamiz
    restarted_db = Database(settings.db_path)
    last = await restarted_db.get_last_selection(77)
    assert last is not None
    assert last.course_title == "Ingliz tili"
    assert last.group_label == "Ertalabki"
    assert last.time_range == "08:00–10:00"
    assert last.duration_hours == 2
    assert await restarted_db.count_selections() == 1


async def test_full_user_flow(settings: Settings, db: Database):
    # 1. /start
    start_msg = _make_message(text="/start")
    await cmd_start(start_msg, db=db)
    start_msg.answer.assert_awaited_once()
    assert start_msg.answer.call_args.args[0] == WELCOME_TEXT

    # 2. Har bir kursni tanlash
    for course in COURSES:
        course_msg = _make_message(text=course.button_text)
        await handle_course_selection(course_msg, db=db)
        course_msg.answer.assert_awaited_once()
        assert course_msg.answer.call_args.kwargs["text"] == course_selected_text(course)

    # 3. Guruh tanlash -> saqlash -> xulosa + murojaat tugmalari
    course = COURSES_BY_KEY["english"]
    group = TIME_GROUPS_BY_KEY["morning"]
    cb_data = GroupSelectCallback(course_key=course.key, group_key=group.key)
    group_cb = _make_callback(cb_data.pack())
    await handle_group_selection(group_cb, cb_data, settings=settings, db=db)

    group_cb.message.edit_text.assert_awaited_once()
    summary = group_cb.message.edit_text.call_args.kwargs["text"]
    assert summary == selection_summary_text(course, group, duration_hours=2)
    assert "Kurs: Ingliz tili" in summary
    assert "Guruh: Ertalabki" in summary
    assert "Vaqt: 08:00–10:00" in summary
    assert "Davomiyligi: 2 soat" in summary
    group_cb.answer.assert_awaited_once()

    saved = await db.get_last_selection(1001)
    assert saved is not None
    assert saved.course_key == "english"
    assert saved.group_key == "morning"

    # 4. Telefon qilish tugmasi
    phone_data = ContactCallback(action="phone", course_key="english", group_key="morning")
    phone_cb = _make_callback(phone_data.pack())
    await handle_phone_contact(phone_cb, phone_data, settings=settings)
    phone_cb.message.answer_contact.assert_awaited_once_with(
        phone_number="+998901234567",
        first_name="O'quv markazi rahbari",
    )
    phone_cb.message.answer.assert_awaited_once()
    assert "+998 90 123 45 67" in phone_cb.message.answer.call_args.kwargs["text"]

    # 5. Orqaga -> guruhlar
    back_groups_cb = _make_callback(NavCallback(action="groups", course_key="english").pack())
    await handle_back_to_groups(
        back_groups_cb,
        NavCallback(action="groups", course_key="english"),
    )
    back_groups_cb.message.edit_text.assert_awaited_once()
    assert back_groups_cb.message.edit_text.call_args.kwargs["text"] == course_selected_text(course)

    # 6. Orqaga -> asosiy menyu
    back_menu_cb = _make_callback(NavCallback(action="main_menu").pack())
    await handle_back_to_main_menu(back_menu_cb)
    back_menu_cb.message.delete.assert_awaited_once()
    back_menu_cb.message.answer.assert_awaited_once()


async def test_phone_contact_graceful_fallback_on_api_error(settings: Settings):
    phone_data = ContactCallback(action="phone", course_key="math", group_key="noon")
    phone_cb = _make_callback(phone_data.pack())
    phone_cb.message.answer_contact.side_effect = TelegramBadRequest(
        method=SendContact(chat_id=1001, phone_number="+998901234567", first_name="Test"),
        message="Bad Request: invalid phone number",
    )
    await handle_phone_contact(phone_cb, phone_data, settings=settings)
    phone_cb.message.answer.assert_awaited_once()
    assert "+998 90 123 45 67" in phone_cb.message.answer.call_args.kwargs["text"]


async def test_edge_cases_and_error_handler(settings: Settings, db: Database):
    # Noto'g'ri callback
    invalid_data = GroupSelectCallback(course_key="nonexistent", group_key="morning")
    invalid_cb = _make_callback(invalid_data.pack())
    await handle_group_selection(invalid_cb, invalid_data, settings=settings, db=db)
    invalid_cb.answer.assert_awaited_once()
    assert invalid_cb.answer.call_args.kwargs["show_alert"] is True

    # Eskirgan / noma'lum callback
    unknown_cb = _make_callback("old:button:123")
    await handle_unknown_callback(unknown_cb)
    unknown_cb.answer.assert_awaited_once()
    assert unknown_cb.answer.call_args.kwargs["show_alert"] is True

    # Kutilmagan matnli xabar
    unknown_msg = _make_message(text="Salom qandaysiz?")
    await handle_unknown_message(unknown_msg)
    unknown_msg.answer.assert_awaited_once()
    assert unknown_msg.answer.call_args.args[0] == UNKNOWN_MESSAGE_TEXT

    # Global error handler
    err_msg = _make_message(text="/start")
    fake_event = SimpleNamespace(
        exception=RuntimeError("Simulyatsiya qilingan xato"),
        update=SimpleNamespace(message=err_msg, callback_query=None),
    )
    handled = await global_error_handler(fake_event)
    assert handled is True
    err_msg.answer.assert_awaited_once()


async def test_dispatcher_real_routing(settings: Settings, db: Database):
    """aiogram Dispatcher orqali haqiqiy Update obyektlari to'g'ri marshrutlanishini tekshiradi."""
    dp = Dispatcher()
    dp["settings"] = settings
    dp["db"] = db
    dp.include_router(router)

    captured_methods = []

    fake_bot = AsyncMock()

    async def capture_call(method, request_timeout=None):
        captured_methods.append(method)
        if isinstance(method, (SendMessage, EditMessageText, SendContact)):
            return True
        if isinstance(method, AnswerCallbackQuery):
            return True
        return True

    fake_bot.side_effect = capture_call
    fake_bot.id = 999999

    user = User(id=2002, is_bot=False, first_name="Dilshod", last_name="Karimov", username="dilshod")
    chat = Chat(id=2002, type="private")

    async def feed(update_id: int, message: Message | None = None, callback_query: CallbackQuery | None = None):
        update = Update(update_id=update_id, message=message, callback_query=callback_query)
        await dp.feed_update(fake_bot, update)

    # /start
    start_msg = Message(
        message_id=1,
        date=1700000000,
        chat=chat,
        from_user=user,
        text="/start",
    )
    await feed(1, message=start_msg)
    assert isinstance(captured_methods[-1], SendMessage)
    assert captured_methods[-1].text == WELCOME_TEXT

    # Kurs tanlash: Dasturlash
    course_msg = Message(
        message_id=2,
        date=1700000001,
        chat=chat,
        from_user=user,
        text="💻 Dasturlash",
    )
    await feed(2, message=course_msg)
    assert isinstance(captured_methods[-1], SendMessage)
    assert "Dasturlash kursi" in captured_methods[-1].text

    # Inline guruh tanlash: Peshindan keyingi
    cb = CallbackQuery(
        id="cb-1",
        from_user=user,
        chat_instance="inst-1",
        message=Message(
            message_id=3,
            date=1700000002,
            chat=chat,
            from_user=user,
            text="placeholder",
        ),
        data=GroupSelectCallback(course_key="programming", group_key="afternoon").pack(),
    )
    await feed(3, callback_query=cb)
    assert any(isinstance(m, EditMessageText) and "14:00–16:00" in m.text for m in captured_methods)
    assert await db.get_last_selection(2002) is not None

    # Kutilmagan xabar
    unknown = Message(
        message_id=4,
        date=1700000003,
        chat=chat,
        from_user=user,
        text="asdfghjkl",
    )
    await feed(4, message=unknown)
    assert isinstance(captured_methods[-1], SendMessage)
    assert captured_methods[-1].text == UNKNOWN_MESSAGE_TEXT
