Python 3.13.7 (tags/v3.13.7:bcee1c3, Aug 14 2025, 14:15:11) [MSC v.1944 64 bit (AMD64)] on win32
Enter "help" below or click "Help" above for more information.

from telegram import (
    InlineKeyboardButton, InlineKeyboardMarkup,
    KeyboardButton, ReplyKeyboardMarkup, Update
)
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, filters, ContextTypes, ConversationHandler
)

BOT_TOKEN = "8493803252:AAGAkf55ymLo20xaeEBMOMtxLTw97IOe-v8"

# Список админов
ADMIN_IDS = [7977265073]

# Торговые точки
STORES = [
    "📍 Волоколамское шоссе 71к1",
    "📍 Пресненская набережная 10с2",
    "📍 Ленинградское шоссе 228",
    "📍 Квартал Ивакино к9",
    "📍 Улица 9 Мая, 8А"
]

# Шаблоны сообщений админа
ADMIN_TEMPLATES = [
    "Ваш заказ в пути 🚚",
    "Ожидайте звонка менеджера ☎️",
    "Ваш заказ готов к выдаче ✅",
    "Написать свой текст…"
]

# Состояния
user_data = {}
order_counter = 100
active_orders = {}
order_history = {}
reply_to_client = {}

# ConversationHandler
ADMIN_REPLY = range(1)


def is_admin(user_id):
    return user_id in ADMIN_IDS


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    kb = [[InlineKeyboardButton("📜 Мои заказы", callback_data="history")]]
    reply_markup = InlineKeyboardMarkup(kb)

    await update.message.reply_text(
        "🎉 Добро пожаловать в бота *12К*!

"
        "Введите номер вашей бонусной программы:",
        reply_markup=reply_markup
    )


async def bonus_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.message.from_user.id
    if user_id not in user_data:
        user_data[user_id] = {}
    user_data[user_id]["bonus"] = update.message.text

    phone_button = KeyboardButton("📱 Отправить номер", request_contact=True)
    reply_markup = ReplyKeyboardMarkup([[phone_button]], resize_keyboard=True, one_time_keyboard=True)
    await update.message.reply_text("Спасибо! Теперь отправьте ваш номер телефона:", reply_markup=reply_markup)


async def phone_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    phone = update.message.contact.phone_number
    user_id = update.message.from_user.id
    user_data[user_id]["phone"] = phone
    await choose_store(update, context, user_id)


async def choose_store(update: Update, context: ContextTypes.DEFAULT_TYPE, user_id=None):
    if user_id is None:
        user_id = update.message.from_user.id
    keyboard = [[InlineKeyboardButton(store, callback_data=f"store:{store}")] for store in STORES]
    reply_markup = InlineKeyboardMarkup(keyboard)

    if isinstance(update, Update) and update.message:
        await update.message.reply_text("Выберите торговую точку:", reply_markup=reply_markup)
    else:
        await context.bot.send_message(user_id, "Выберите торговую точку:", reply_markup=reply_markup)


async def store_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    store = query.data.split(":", 1)[1]
    user_id = query.from_user.id
    user_data[user_id]["store"] = store

    await query.edit_message_text(
        text=f"📍 Вы выбрали: {store}

Теперь напишите ваш заказ (товар и количество):"
    )


async def order_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global order_counter
    user_id = update.message.from_user.id

    if user_id not in user_data or "store" not in user_data[user_id]:
        await update.message.reply_text("Сначала начните заказ через /start")
        return

    order_counter += 1
    order_id = f"#{order_counter}"

    order_text = update.message.text
    phone = user_data[user_id]["phone"]
    store = user_data[user_id]["store"]
    bonus = user_data[user_id].get("bonus", "—")

    user = update.message.from_user
    username = f"@{user.username}" if user.username else "—"
    fullname = f"{user.first_name or ''} {user.last_name or ''}".strip() or "—"

    active_orders[order_id] = user_id

    # История заказов
    if user_id not in order_history:
        order_history[user_id] = []
    order_history[user_id].append({
        "id": order_id,
        "store": store,
        "text": order_text,
        "status": "⏳ Ожидает подтверждения"
    })
    order_history[user_id] = order_history[user_id][-5:]

    await update.message.reply_text(
        f"✅ Ваш заказ {order_id} оформлен!

"
        f"📍 Точка: {store}
"
        f"📱 Телефон: {phone}
"
        f"🎁 Бонусная программа: {bonus}
... "
...         f"🛒 Заказ: {order_text}
... 
... "
...         f"⏳ Ожидает подтверждения администратора..."
...     )
... 
...     # Кнопки для админов
...     keyboard = [
...         [
...             InlineKeyboardButton("✅ Принять", callback_data=f"accept:{order_id}"),
...             InlineKeyboardButton("❌ Отклонить", callback_data=f"reject:{order_id}"),
...             InlineKeyboardButton("💬 Ответить клиенту", callback_data=f"reply:{order_id}")
...         ]
...     ]
...     reply_markup = InlineKeyboardMarkup(keyboard)
... 
...     # Отправка всем админам
...     for admin_id in ADMIN_IDS:
...         await context.bot.send_message(
...             chat_id=admin_id,
...             text=(
...                 f"📦 Новый заказ {order_id}!
... 
... "
...                 f"📍 Точка: {store}
... "
...                 f"👤 Пользователь: {fullname}
... "
...                 f"🔗 Username: {username}
... "
...                 f"🆔 ID: {user.id}
... "
...                 f"📱 Телефон: {phone}
... "
...                 f"🎁 Бонусная программа: {bonus}
... "
...                 f"🛒 Заказ: {order_text}"
...             ),
...             reply_markup=reply_markup
...         )
... 
...     del user_data[user_id]
... 
... 
... # Здесь продолжается код для admin_action, admin_send_reply, repeat_order, show_history и main()
... # Полный код как в предыдущем сообщении
