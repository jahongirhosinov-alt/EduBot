# EduBot — O‘quv markazi Telegram boti

Python 3, **aiogram 3** va **SQLite (`aiosqlite`)** asosida yaratilgan zamonaviy Telegram bot.

## Tuzilma

- `main.py` — botni ishga tushirish nuqtasi
- `config.py` — `.env` yuklash, kurslar, dars vaqtlari va aloqa sozlamalari
- `database.py` — foydalanuvchi va tanlovlarni SQLite ga saqlash
- `keyboards.py` — Reply va Inline tugmalar (`CallbackData` bilan)
- `texts.py` — o‘zbek tilidagi barcha xabar shablonlari
- `handlers.py` — buyruqlar, tugma handlerlari va xatolarni qayta ishlash
- `.env` — shaxsiy sozlamalar (token va aloqa ma'lumotlari)
- `.env.example` — sozlamalar namunasi
- `tests/test_bot.py` — avtomatik testlar

## Ishga tushirish

1. `.env` faylini ochib, quyidagi qiymatlarni haqiqiysiga almashtiring:
   ```env
   BOT_TOKEN=1234567890:ABCDEF...
   ADMIN_NAME=O'quv markazi rahbari
   ADMIN_PHONE=+998901234567
   ADMIN_TELEGRAM_USERNAME=sizning_username
   ```
2. Virtual muhitni faollashtiring:
   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```
3. (Agar hali o‘rnatilmagan bo‘lsa) kutubxonalarni o‘rnating:
   ```powershell
   pip install -r requirements.txt
   ```
4. Botni ishga tushiring:
   ```powershell
   python main.py
   ```

## Kurslar va dars vaqtlarini o‘zgartirish

`config.py` faylidagi `COURSES` va `TIME_GROUPS` ro‘yxatlarini tahrirlashingiz mumkin. Dars davomiyligini `.env` dagi `LESSON_DURATION_HOURS` orqali o‘zgartirish mumkin.

## Avtomatik testlarni ishga tushirish

```powershell
.\.venv\Scripts\pytest.exe -v
```
