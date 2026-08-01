# -*- coding: utf-8 -*-
"""
Yo'lovchi / Shofyor arizalarini yig'uvchi Telegram bot.

Ishlash tartibi:
- /start bosilganda foydalanuvchidan "Yo'lovchiman" yoki "Shofyorman" so'raladi
- Yo'lovchi tanlansa: qayerdan -> qayerga (viloyat/tuman tanlash orqali) -> telefon
  raqami so'raladi, so'ng ariza mos yo'nalish guruhiga (yoki topilmasa standart
  guruhga) va adminning shaxsiy chatiga yuboriladi
- Shofyor tanlansa: adminning shaxsiy linki yuboriladi
- Admin uchun /stats buyrug'i - statistika (nechta odam start bosgan,
  kim yo'lovchi/shofyor tanlagan, kim qaysi bosqichda to'xtab qolgan)
- Admin guruhda /setgroup buyrug'ini yuborsa, o'sha guruh standart
  (mos yo'nalish topilmasa ishlatiladigan) guruh sifatida saqlanadi
- Admin biror guruhda /addroute Qayerdan Qayerga buyrug'ini yuborsa,
  o'sha aniq yo'nalishdagi arizalar shu guruhga tushadi
  (masalan: /addroute Sirdaryo Toshkent)
- /delroute Qayerdan Qayerga - yo'nalish bog'lanishini o'chiradi
- /routes - barcha bog'langan yo'nalishlar ro'yxatini ko'rsatadi
- Admin kanalda/guruhda /setchannel buyrug'ini yuborsa, botga shaxsiy
  chatda yozilgan barcha xabarlar (kim yozgani, ID'si bilan) o'sha
  joyga forward qilib turiladi
"""

import html
import logging
import os
import sqlite3
from datetime import datetime

from dotenv import load_dotenv
from regions import REGIONS
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    ReplyKeyboardRemove,
)
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# ==================== SOZLAMALAR (.env fayldan o'qiladi) ====================
load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))
ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "")
DB_PATH = os.getenv("DB_PATH", "bot.db")
SIZ_KIMSIZ_IMAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "siz_kimsiz.png")
SUSPICIOUS_PHONE_THRESHOLD = int(os.getenv("SUSPICIOUS_PHONE_THRESHOLD", "3"))

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN topilmadi. .env faylida BOT_TOKEN qiymatini kiriting.")
if not ADMIN_ID:
    raise RuntimeError("ADMIN_ID topilmadi. .env faylida ADMIN_ID qiymatini kiriting.")

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# ==================== SUHBAT HOLATLARI ====================
CHOOSING_ROLE, FROM_REGION, FROM_DISTRICT, TO_REGION, TO_DISTRICT, ASK_PHONE = range(6)

STEP_NAMES = {
    "start": "Bot ishga tushirildi (rol tanlanmagan)",
    "ask_from": "\"Qayerdan\" tanlanmoqda bosqichida to'xtagan",
    "ask_to": "\"Qayerga\" tanlanmoqda bosqichida to'xtagan",
    "ask_phone": "Telefon raqami so'ralmoqda bosqichida to'xtagan",
    "completed_passenger": "Yo'lovchi - arizani to'liq yakunlagan",
    "completed_driver": "Shofyor - adminga yo'naltirilgan",
}

PASSENGER_CB = "role_passenger"
DRIVER_CB = "role_driver"

REGION_SUFFIXES = (" viloyati", " shahri", " Respublikasi")


def canonical_region(region_name):
    """'Sirdaryo viloyati' -> 'Sirdaryo', 'Toshkent shahri' -> 'Toshkent' va h.k."""
    for suffix in REGION_SUFFIXES:
        if region_name.endswith(suffix):
            return region_name[: -len(suffix)]
    return region_name


def normalize(text):
    text = text.strip().lower()
    for ch in ("'", "\u2019", "\u2018", "`"):
        text = text.replace(ch, "")
    return text


REGION_KEY_LOOKUP = {normalize(canonical_region(name)): canonical_region(name) for name, _ in REGIONS}


def resolve_region_key(text):
    """Admin kiritgan matnni ('sirdaryo', 'Toshkent' va h.k.) kanonik kalitga aylantiradi."""
    return REGION_KEY_LOOKUP.get(normalize(text))


# ==================== VILOYAT/TUMAN TUGMALARI ====================
def region_keyboard(flow):
    buttons, row = [], []
    for idx, (name, _places) in enumerate(REGIONS):
        row.append(InlineKeyboardButton(name, callback_data=f"reg|{flow}|{idx}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(buttons)


def district_keyboard(flow, r_idx):
    _name, places = REGIONS[r_idx]
    buttons, row = [], []
    for d_idx, place in enumerate(places):
        row.append(InlineKeyboardButton(place, callback_data=f"dist|{flow}|{r_idx}|{d_idx}"))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    buttons.append([InlineKeyboardButton("\u2b05\ufe0f Orqaga", callback_data=f"back|{flow}")])
    return InlineKeyboardMarkup(buttons)


# ==================== DATABAZA ====================
def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = db()
    conn.execute(
        """CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            first_name TEXT,
            role TEXT,
            step TEXT,
            completed INTEGER DEFAULT 0,
            started_at TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            first_name TEXT,
            from_location TEXT,
            to_location TEXT,
            phone TEXT,
            created_at TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT
        )"""
    )
    conn.execute(
        """CREATE TABLE IF NOT EXISTS route_groups (
            from_region TEXT,
            to_region TEXT,
            group_id INTEGER,
            group_title TEXT,
            PRIMARY KEY (from_region, to_region)
        )"""
    )
    try:
        conn.execute("ALTER TABLE users ADD COLUMN banned INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass  # ustun allaqachon mavjud
    conn.commit()
    conn.close()


def upsert_user(user_id, username, first_name, role=None, step=None, completed=None):
    conn = db()
    row = conn.execute("SELECT * FROM users WHERE user_id=?", (user_id,)).fetchone()
    if row is None:
        conn.execute(
            "INSERT INTO users (user_id, username, first_name, role, step, completed, started_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (
                user_id,
                username,
                first_name,
                role,
                step or "start",
                1 if completed else 0,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
    else:
        fields = ["username=?", "first_name=?"]
        values = [username, first_name]
        if role is not None:
            fields.append("role=?")
            values.append(role)
        if step is not None:
            fields.append("step=?")
            values.append(step)
        if completed is not None:
            fields.append("completed=?")
            values.append(1 if completed else 0)
        values.append(user_id)
        conn.execute(f"UPDATE users SET {', '.join(fields)} WHERE user_id=?", values)
    conn.commit()
    conn.close()


def save_application(user_id, username, first_name, from_loc, to_loc, phone):
    conn = db()
    conn.execute(
        "INSERT INTO applications (user_id, username, first_name, from_location, to_location, phone, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, username, first_name, from_loc, to_loc, phone, datetime.now().isoformat(timespec="seconds")),
    )
    conn.commit()
    conn.close()


def get_setting(key):
    conn = db()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else None


def set_setting(key, value):
    conn = db()
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, str(value)),
    )
    conn.commit()
    conn.close()


def set_route_group(from_region, to_region, group_id, group_title):
    conn = db()
    conn.execute(
        "INSERT INTO route_groups (from_region, to_region, group_id, group_title) "
        "VALUES (?, ?, ?, ?) "
        "ON CONFLICT(from_region, to_region) DO UPDATE SET "
        "group_id=excluded.group_id, group_title=excluded.group_title",
        (from_region, to_region, group_id, group_title),
    )
    conn.commit()
    conn.close()


def get_route_group(from_region, to_region):
    conn = db()
    row = conn.execute(
        "SELECT group_id FROM route_groups WHERE from_region=? AND to_region=?",
        (from_region, to_region),
    ).fetchone()
    conn.close()
    return row["group_id"] if row else None


def delete_route_group(from_region, to_region):
    conn = db()
    cur = conn.execute(
        "DELETE FROM route_groups WHERE from_region=? AND to_region=?",
        (from_region, to_region),
    )
    conn.commit()
    deleted = cur.rowcount > 0
    conn.close()
    return deleted


def list_route_groups():
    conn = db()
    rows = conn.execute(
        "SELECT from_region, to_region, group_title FROM route_groups "
        "ORDER BY from_region, to_region"
    ).fetchall()
    conn.close()
    return rows


def is_banned(user_id):
    conn = db()
    row = conn.execute("SELECT banned FROM users WHERE user_id=?", (user_id,)).fetchone()
    conn.close()
    return bool(row and row["banned"])


def set_banned(user_id, banned):
    conn = db()
    row = conn.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,)).fetchone()
    if row:
        conn.execute("UPDATE users SET banned=? WHERE user_id=?", (1 if banned else 0, user_id))
    else:
        conn.execute(
            "INSERT INTO users (user_id, username, first_name, role, step, completed, started_at, banned) "
            "VALUES (?, NULL, NULL, NULL, 'start', 0, ?, ?)",
            (user_id, datetime.now().isoformat(timespec="seconds"), 1 if banned else 0),
        )
    conn.commit()
    conn.close()


def distinct_phones_for_user(user_id):
    conn = db()
    rows = conn.execute(
        "SELECT DISTINCT phone FROM applications WHERE user_id=? ORDER BY id", (user_id,)
    ).fetchall()
    conn.close()
    return [r["phone"] for r in rows]


# ==================== FOYDALANUVCHI OQIMI ====================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user

    if is_banned(user.id):
        await update.message.reply_text(
            "\U0001F6AB Siz botdan foydalanishda cheklangansiz.\n"
            "Savollar bo'lsa, administratorga murojaat qiling."
        )
        return ConversationHandler.END

    upsert_user(user.id, user.username, user.first_name, role=None, step="start", completed=0)

    await update.message.reply_text(
        "Yo'lchiGo botga xush kelibsiz! Botdan foydalanish orqali "
        '<a href="https://telegra.ph/Ommaviy-oferta-08-01-8">ommaviy oferta</a> '
        "qabul qilingan hisoblanadi \u2705",
        parse_mode="HTML",
        disable_web_page_preview=True,
    )

    keyboard = InlineKeyboardMarkup(
        [
            [InlineKeyboardButton("\U0001F9CD Yo'lovchiman", callback_data=PASSENGER_CB)],
            [InlineKeyboardButton("\U0001F695 Shofyorman", callback_data=DRIVER_CB)],
        ]
    )
    with open(SIZ_KIMSIZ_IMAGE, "rb") as photo:
        await update.message.reply_photo(
            photo=photo,
            caption="\U0001F464 Siz kimsiz?",
            reply_markup=keyboard,
        )
    return CHOOSING_ROLE


async def role_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    if query.data == DRIVER_CB:
        upsert_user(user.id, user.username, user.first_name, role="driver", step="completed_driver", completed=1)
        await query.edit_message_caption(
            caption=(
                "Siz \U0001F695 shofyor sifatida ro'yxatdan o'tdingiz.\n\n"
                "Savollaringiz bo'lsa, quyidagi admin bilan bog'laning:\n"
                f"\U0001F464 https://t.me/{ADMIN_USERNAME}"
            )
        )
        return ConversationHandler.END

    # yo'lovchi
    upsert_user(user.id, user.username, user.first_name, role="passenger", step="ask_from")
    await query.edit_message_caption(caption="\u2705 Yo'lovchi tanlandi")
    await context.bot.send_message(
        chat_id=query.message.chat_id,
        text="\U0001F4CD Qayerdan jo'naysiz?",
        reply_markup=region_keyboard("f"),
    )
    return FROM_REGION


async def region_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    _prefix, flow, r_idx = query.data.split("|")
    r_idx = int(r_idx)
    region_name = REGIONS[r_idx][0]

    if flow == "f":
        question = f"\U0001F4CD {region_name}ning qayeridan ketasiz?"
    else:
        question = f"\U0001F3AF {region_name}ning qayeriga borasiz?"

    await query.edit_message_text(
        question,
        reply_markup=district_keyboard(flow, r_idx),
    )
    return FROM_DISTRICT if flow == "f" else TO_DISTRICT


async def back_pressed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    _prefix, flow = query.data.split("|")
    title = "\U0001F4CD Qayerdan jo'naysiz?" if flow == "f" else "\U0001F3AF Qayerga bormoqchisiz?"
    await query.edit_message_text(
        f"{title}",
        reply_markup=region_keyboard(flow),
    )
    return FROM_REGION if flow == "f" else TO_REGION


async def district_selected(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    user = query.from_user

    _prefix, flow, r_idx, d_idx = query.data.split("|")
    r_idx, d_idx = int(r_idx), int(d_idx)
    region_name, places = REGIONS[r_idx]
    place = places[d_idx]
    location = f"{region_name}, {place}"

    if flow == "f":
        context.user_data["from_location"] = location
        context.user_data["from_region"] = canonical_region(region_name)
        upsert_user(user.id, user.username, user.first_name, step="ask_to")
        await query.edit_message_text(f"\u2705 Ketish joyi: {location}")
        await context.bot.send_message(
            chat_id=query.message.chat_id,
            text="\U0001F3AF Qayerga bormoqchisiz?",
            reply_markup=region_keyboard("t"),
        )
        return TO_REGION

    context.user_data["to_location"] = location
    context.user_data["to_region"] = canonical_region(region_name)
    upsert_user(user.id, user.username, user.first_name, step="ask_phone")
    await query.edit_message_text(f"\u2705 Borish joyi: {location}")
    await context.bot.send_message(
        chat_id=query.message.chat_id,
        text="Aloqa uchun telefon raqamingizni yozib yuboring.\nMasalan: +998901234567",
    )
    return ASK_PHONE


async def ask_phone(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if update.message.contact:
        phone = update.message.contact.phone_number
    else:
        phone = update.message.text.strip()

    from_loc = context.user_data.get("from_location", "-")
    to_loc = context.user_data.get("to_location", "-")

    previous_phones = distinct_phones_for_user(user.id)

    upsert_user(user.id, user.username, user.first_name, step="completed_passenger", completed=1)
    save_application(user.id, user.username, user.first_name, from_loc, to_loc, phone)

    if phone not in previous_phones and len(previous_phones) + 1 >= SUSPICIOUS_PHONE_THRESHOLD:
        all_phones = previous_phones + [phone]
        alert_text = (
            "\u26A0\uFE0F <b>Shubhali holat</b>\n\n"
            f"ID: <code>{user.id}</code>\n"
            f"Ism: {html.escape(user.first_name or '-')}\n\n"
            "Ushbu foydalanuvchi turli xil telefon raqamlar yubordi:\n"
            + "\n".join(f"- {html.escape(p)}" for p in all_phones)
            + f"\n\nBloklash uchun: /ban {user.id}"
        )
        try:
            await context.bot.send_message(chat_id=ADMIN_ID, text=alert_text, parse_mode="HTML")
        except Exception as e:
            logger.warning("Shubhali holat haqida ogohlantirishda xatolik: %s", e)

    await update.message.reply_text(
        "Rahmat! Buyurtmangiz qabul qilindi. Tez orada siz bilan bog'lanishadi. Yangi buyurtmalar uchun /start ni bosing!",
        reply_markup=ReplyKeyboardRemove(),
    )

    # adminning o'ziga va guruhga yuborish
    name = html.escape(user.first_name or "-")
    username = html.escape("@" + user.username) if user.username else "-"
    from_esc = html.escape(from_loc)
    to_esc = html.escape(to_loc)
    phone_esc = html.escape(phone)

    text = (
        "\U0001F514 <b>Yangi yo'lovchi</b>\n\n"
        f"<b>\U0001F695 Ketish joyi: {from_esc}</b>\n\n"
        f"<b>\U0001F3E0 Borish joyi: {to_esc}</b>\n\n"
        f"\U0001F4CD Ism: {name}\n\n"
        f"\U0001F4F1 Telegram: {username}\n\n"
        f"\U0001F4DE Telefon: {phone_esc}"
    )

    target_group_id = get_route_group(
        context.user_data.get("from_region"), context.user_data.get("to_region")
    )
    if not target_group_id:
        target_group_id = get_setting("group_id")

    if target_group_id:
        try:
            await context.bot.send_message(chat_id=int(target_group_id), text=text, parse_mode="HTML")
        except Exception as e:
            logger.warning("Guruhga yuborishda xatolik: %s", e)

    return ConversationHandler.END


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Bekor qilindi. Qaytadan boshlash uchun /start bosing.",
        reply_markup=ReplyKeyboardRemove(),
    )
    return ConversationHandler.END


# ==================== ADMIN QISMI ====================
async def set_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if update.effective_chat.type not in ("group", "supergroup"):
        await update.message.reply_text("Bu buyruq faqat guruhda ishlatiladi.")
        return
    set_setting("group_id", update.effective_chat.id)
    await update.message.reply_text(
        "\u2705 Ushbu guruh standart guruh sifatida belgilandi.\n"
        "Mos yo'nalish guruhi topilmagan barcha arizalar shu yerga tushadi."
    )


async def set_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    if user is None or user.id != ADMIN_ID:
        return
    chat = update.effective_chat
    if chat.type not in ("channel", "group", "supergroup"):
        await update.effective_message.reply_text(
            "Bu buyruq kanal yoki guruhda ishlatiladi."
        )
        return
    set_setting("channel_id", chat.id)
    await update.effective_message.reply_text(
        "\u2705 Ushbu joy botga yozilgan barcha xabarlarni kuzatish uchun kanal sifatida belgilandi."
    )


async def forward_to_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Botga shaxsiy chatda yozilgan har bir xabarni kuzatuv kanaliga forward qiladi."""
    if update.effective_chat is None or update.effective_chat.type != "private":
        return
    channel_id = get_setting("channel_id")
    if not channel_id:
        return

    user = update.effective_user
    message = update.effective_message
    if user is None or message is None:
        return

    username = f" | @{user.username}" if user.username else ""
    info_text = (
        f"\U0001F464 ID: <code>{user.id}</code>{username}\n"
        f"Ism: {html.escape(user.first_name or '-')}"
    )
    try:
        await context.bot.send_message(chat_id=int(channel_id), text=info_text, parse_mode="HTML")
        await context.bot.forward_message(
            chat_id=int(channel_id),
            from_chat_id=user.id,
            message_id=message.message_id,
        )
    except Exception as e:
        logger.warning("Kanalga forward qilishda xatolik: %s", e)


async def add_route(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if update.effective_chat.type not in ("group", "supergroup"):
        await update.message.reply_text(
            "Bu buyruq faqat guruhda ishlatiladi.\nMisol: /addroute Sirdaryo Toshkent"
        )
        return
    if len(context.args) != 2:
        await update.message.reply_text(
            "Foydalanish: /addroute <Qayerdan> <Qayerga>\nMisol: /addroute Sirdaryo Toshkent"
        )
        return

    from_key = resolve_region_key(context.args[0])
    to_key = resolve_region_key(context.args[1])
    if not from_key or not to_key:
        valid = ", ".join(sorted(set(REGION_KEY_LOOKUP.values())))
        await update.message.reply_text(
            "Viloyat nomi tanilmadi. To'g'ri nomlardan foydalaning:\n" + valid
        )
        return

    set_route_group(from_key, to_key, update.effective_chat.id, update.effective_chat.title or "")
    await update.message.reply_text(
        f"\u2705 {from_key} \u2192 {to_key} yo'nalishi ushbu guruhga bog'landi."
    )


async def del_route(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if len(context.args) != 2:
        await update.message.reply_text("Foydalanish: /delroute <Qayerdan> <Qayerga>")
        return

    from_key = resolve_region_key(context.args[0])
    to_key = resolve_region_key(context.args[1])
    if not from_key or not to_key:
        await update.message.reply_text("Viloyat nomi tanilmadi.")
        return

    if delete_route_group(from_key, to_key):
        await update.message.reply_text(f"\U0001F5D1 {from_key} \u2192 {to_key} yo'nalishi o'chirildi.")
    else:
        await update.message.reply_text("Bunday yo'nalish topilmadi.")


async def list_routes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    rows = list_route_groups()
    if not rows:
        await update.message.reply_text(
            "Hozircha hech qanday yo'nalish-guruh bog'lanishi yo'q.\n"
            "Qo'shish uchun guruhda: /addroute Qayerdan Qayerga"
        )
        return

    lines = ["\U0001F5FA <b>Yo'nalish - guruh bog'lanishlari:</b>", ""]
    for row in rows:
        title = row["group_title"] or "(nomsiz guruh)"
        lines.append(f"{row['from_region']} \u2192 {row['to_region']}: {title}")
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def ban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Foydalanish: /ban <user_id>")
        return
    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID raqam bo'lishi kerak. Masalan: /ban 123456789")
        return

    set_banned(target_id, True)
    await update.message.reply_text(f"\U0001F6AB ID {target_id} bloklandi.")


async def unban_user(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return
    if not context.args:
        await update.message.reply_text("Foydalanish: /unban <user_id>")
        return
    try:
        target_id = int(context.args[0])
    except ValueError:
        await update.message.reply_text("ID raqam bo'lishi kerak. Masalan: /unban 123456789")
        return

    set_banned(target_id, False)
    await update.message.reply_text(f"\u2705 ID {target_id} blokdan chiqarildi.")


async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ADMIN_ID:
        return

    conn = db()
    total = conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"]
    passengers_started = conn.execute(
        "SELECT COUNT(*) c FROM users WHERE role='passenger'"
    ).fetchone()["c"]
    passengers_done = conn.execute(
        "SELECT COUNT(*) c FROM users WHERE role='passenger' AND completed=1"
    ).fetchone()["c"]
    drivers = conn.execute("SELECT COUNT(*) c FROM users WHERE role='driver'").fetchone()["c"]
    stuck_rows = conn.execute(
        "SELECT step, COUNT(*) c FROM users WHERE completed=0 GROUP BY step"
    ).fetchall()
    total_applications = conn.execute("SELECT COUNT(*) c FROM applications").fetchone()["c"]
    conn.close()

    lines = [
        "\U0001F4CA *Statistika*",
        "",
        f"Jami /start bosganlar: {total}",
        f"Yo'lovchi tanlaganlar: {passengers_started} (arizani to'liq yakunlagan: {passengers_done})",
        f"Shofyor tanlaganlar: {drivers}",
        f"Jami tushgan arizalar: {total_applications}",
        "",
        "\U0001F6D1 *Qaysi bosqichda to'xtab qolishgan:*",
    ]
    if stuck_rows:
        for row in stuck_rows:
            name = STEP_NAMES.get(row["step"], row["step"])
            lines.append(f"- {name}: {row['c']} kishi")
    else:
        lines.append("- Hech kim to'xtab qolmagan")

    await update.message.reply_text("\n".join(lines), parse_mode="Markdown")


# ==================== ISHGA TUSHIRISH ====================
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).job_queue(None).build()

    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            CHOOSING_ROLE: [CallbackQueryHandler(role_chosen, pattern=f"^({PASSENGER_CB}|{DRIVER_CB})$")],
            FROM_REGION: [CallbackQueryHandler(region_selected, pattern=r"^reg\|f\|\d+$")],
            FROM_DISTRICT: [
                CallbackQueryHandler(district_selected, pattern=r"^dist\|f\|\d+\|\d+$"),
                CallbackQueryHandler(back_pressed, pattern=r"^back\|f$"),
            ],
            TO_REGION: [CallbackQueryHandler(region_selected, pattern=r"^reg\|t\|\d+$")],
            TO_DISTRICT: [
                CallbackQueryHandler(district_selected, pattern=r"^dist\|t\|\d+\|\d+$"),
                CallbackQueryHandler(back_pressed, pattern=r"^back\|t$"),
            ],
            ASK_PHONE: [
                MessageHandler(filters.CONTACT | (filters.TEXT & ~filters.COMMAND), ask_phone)
            ],
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )

    app.add_handler(conv_handler)
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("setgroup", set_group))
    app.add_handler(CommandHandler("setchannel", set_channel))
    app.add_handler(CommandHandler("addroute", add_route))
    app.add_handler(CommandHandler("delroute", del_route))
    app.add_handler(CommandHandler("routes", list_routes))
    app.add_handler(CommandHandler("ban", ban_user))
    app.add_handler(CommandHandler("unban", unban_user))

    # Shaxsiy chatdagi barcha xabarlarni kuzatuv kanaliga forward qilish
    # (group=1 - ConversationHandlerdan keyin, undan mustaqil ravishda ishlaydi)
    app.add_handler(MessageHandler(filters.ChatType.PRIVATE & ~filters.COMMAND, forward_to_channel), group=1)

    logger.info("Bot ishga tushdi...")
    app.run_polling()


if __name__ == "__main__":
    main()
