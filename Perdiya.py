import asyncio
import logging
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher
from aiogram.filters import Command
from aiogram.types import Message


logging.basicConfig(level=logging.INFO)

TOKEN = "8688777990:AAFCphrtWaRbS8Oior--eG2-OP3nOzCH75U"

# Вставь сюда свой Telegram ID.
# Узнать можно командой /myid после запуска бота.
ADMIN_IDS = {5116800314}

DB_NAME = "city_bot.db"

bot = Bot(token=TOKEN)
dp = Dispatcher()


def db_connect():
    return sqlite3.connect(DB_NAME)


def init_db():
    with db_connect() as conn:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                display_name TEXT,
                salary INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS court_calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                text TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

        conn.commit()


def is_admin(message: Message) -> bool:
    return message.from_user.id in ADMIN_IDS


def register_user(message: Message):
    with db_connect() as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE telegram_id = ?",
            (message.from_user.id,)
        )
        user = cursor.fetchone()

        if user:
            return user[0]

        cursor.execute("""
            INSERT INTO users (
                telegram_id,
                username,
                first_name,
                last_name,
                display_name,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            message.from_user.id,
            message.from_user.username,
            message.from_user.first_name,
            message.from_user.last_name,
            message.from_user.full_name,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()
        return cursor.lastrowid


def get_user_by_public_id(public_id: int):
    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, telegram_id, username, first_name, last_name, display_name, salary, created_at
            FROM users
            WHERE id = ?
        """, (public_id,))
        return cursor.fetchone()


@dp.message(Command("start"))
async def start_cmd(message: Message):
    user_id = register_user(message)

    await message.answer(
        "🏛 Добро пожаловать в Пердулянско.\n\n"
        f"Ваш личный ID: #{user_id}\n\n"
        "Команды:\n"
        "/profile — мой профиль\n"
        "/setname Имя Фамилия — указать имя и фамилию\n"
        "/balance — мой баланс\n"
        "/myid — мой Telegram ID"
    )


@dp.message(Command("myid"))
async def myid_cmd(message: Message):
    await message.answer(f"Ваш Telegram ID: {message.from_user.id}")


@dp.message(Command("profile"))
async def profile_cmd(message: Message):
    register_user(message)

    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, display_name, username, salary, created_at
            FROM users
            WHERE telegram_id = ?
        """, (message.from_user.id,))
        user = cursor.fetchone()

    await message.answer(
        "👤 Ваш профиль\n\n"
        f"ID: #{user[0]}\n"
        f"Имя: {user[1]}\n"
        f"Username: @{user[2] if user[2] else 'нет'}\n"
        f"Зарплата: {user[3]} ЩЩЩ\n"
        f"Дата регистрации: {user[4]}"
    )


@dp.message(Command("setname"))
async def setname_cmd(message: Message):
    register_user(message)

    name = message.text.replace("/setname", "", 1).strip()

    if len(name.split()) < 2:
        await message.answer("Напиши так: /setname Педир Педоров")
        return

    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users
            SET display_name = ?
            WHERE telegram_id = ?
        """, (name, message.from_user.id))
        conn.commit()

    await message.answer(f"✅ Имя сохранено: {name}")


@dp.message(Command("balance"))
async def balance_cmd(message: Message):
    register_user(message)

    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT salary FROM users WHERE telegram_id = ?",
            (message.from_user.id,)
        )
        salary = cursor.fetchone()[0]

    await message.answer(f"💰 Ваша зарплата: {salary} ЩЩЩ")


@dp.message(Command("users"))
async def users_cmd(message: Message):
    if not is_admin(message):
        await message.answer("⛔ У вас нет доступа.")
        return

    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, display_name, username, salary
            FROM users
            ORDER BY id
        """)
        users = cursor.fetchall()

    if not users:
        await message.answer("Пользователей пока нет.")
        return

    text = "📋 Все пользователи:\n\n"

    for user in users:
        username = f"@{user[2]}" if user[2] else "без username"
        text += f"#{user[0]} | {user[1]} | {username} | {user[3]} ЩЩЩ\n"

    await message.answer(text[:4000])


@dp.message(Command("salary"))
async def salary_cmd(message: Message):
    if not is_admin(message):
        await message.answer("⛔ У вас нет доступа.")
        return

    parts = message.text.split(maxsplit=2)

    if len(parts) < 3:
        await message.answer("Напиши так: /salary ID сумма\nНапример: /salary 3 5000")
        return

    try:
        public_id = int(parts[1])
        amount = int(parts[2])
    except ValueError:
        await message.answer("ID и сумма должны быть числами.")
        return

    user = get_user_by_public_id(public_id)

    if not user:
        await message.answer("Пользователь не найден.")
        return

    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE users
            SET salary = salary + ?
            WHERE id = ?
        """, (amount, public_id))
        conn.commit()

    await bot.send_message(
        chat_id=user[1],
        text=f"💰 Вам начислена зарплата: {amount} ЩЩЩ"
    )

    await message.answer(f"✅ Пользователю #{public_id} начислено {amount} ЩЩЩ")


@dp.message(Command("send"))
async def send_cmd(message: Message):
    if not is_admin(message):
        await message.answer("⛔ У вас нет доступа.")
        return

    parts = message.text.split(maxsplit=2)

    if len(parts) < 3:
        await message.answer("Напиши так: /send ID текст сообщения")
        return

    try:
        public_id = int(parts[1])
    except ValueError:
        await message.answer("ID должен быть числом.")
        return

    text = parts[2]
    user = get_user_by_public_id(public_id)

    if not user:
        await message.answer("Пользователь не найден.")
        return

    await bot.send_message(
        chat_id=user[1],
        text=f"📩 Сообщение из Городского кабинета:\n\n{text}"
    )

    await message.answer(f"✅ Сообщение отправлено пользователю #{public_id}")


@dp.message(Command("court"))
async def court_cmd(message: Message):
    if not is_admin(message):
        await message.answer("⛔ У вас нет доступа.")
        return

    parts = message.text.split(maxsplit=2)

    if len(parts) < 3:
        await message.answer(
            "Напиши так:\n"
            "/court ID причина\n\n"
            "Например:\n"
            "/court 3 Суд по делу о шумной маршрутке"
        )
        return

    try:
        public_id = int(parts[1])
    except ValueError:
        await message.answer("ID должен быть числом.")
        return

    court_text = parts[2]
    user = get_user_by_public_id(public_id)

    if not user:
        await message.answer("Пользователь не найден.")
        return

    with db_connect() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO court_calls (user_id, text, created_at)
            VALUES (?, ?, ?)
        """, (
            public_id,
            court_text,
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))
        conn.commit()

    await bot.send_message(
        chat_id=user[1],
        text=(
            "⚖️ Уведомление о вызове на суд\n\n"
            f"{court_text}\n\n"
            "Это игровое уведомление внутри бота."
        )
    )

    await message.answer(f"✅ Пользователь #{public_id} вызван на суд.")


@dp.message(Command("help"))
async def help_cmd(message: Message):
    text = (
        "Команды пользователя:\n"
        "/start — регистрация\n"
        "/profile — профиль\n"
        "/setname Имя Фамилия — сменить имя\n"
        "/balance — зарплата\n"
        "/myid — узнать Telegram ID\n\n"
        "Команды админа:\n"
        "/users — список всех\n"
        "/salary ID сумма — начислить зарплату\n"
        "/send ID текст — отправить сообщение\n"
        "/court ID причина — вызвать на суд"
    )

    await message.answer(text)


async def main():
    init_db()
    logging.info("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())