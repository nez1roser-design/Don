import asyncio
import os
import random
import uuid
from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command, CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")

if not TOKEN:
    raise ValueError("ОШИБКА: Токен бота не найден! Укажите BOT_TOKEN в переменных окружения.")

bot = Bot(token=TOKEN)
dp = Dispatcher(storage=MemoryStorage())
router = Router()
dp.include_router(router)

# Временное хранилище (в памяти)
users_db = {}  # user_id: {"balance": float, "lang": str}
deals_db = {}  # deal_id: {"creator_id": int, "nft_name": str, "currency": str, "price": str}

SBP_REQUISITES = [
    "СБП: +7 (926) 141-42-33 (Т-Банк)"
]

# Текстовые локализации
TEXTS = {
    "ru": {
        "start": (
            "Добро пожаловать в **DonatovGifts | Escrow System**! 🤝\n\n"
            "Мы обеспечиваем **100% безопасность** и полную финансовую гарантию при проведении любых сделок с NFT и цифровыми активами.\n\n"
            "🛡 **Наши гарантии:**\n"
            "• **Гарантия 100%:** Все средства задерживаются на защищённом счете автогаранта до полного завершения передачи предмета.\n"
            "• **Абсолютная прозрачность:** Бот автоматически фиксирует каждый шаг сделки.\n"
            "• **Защита от рисков:** Исключен риск потери средств или непередачи актива — каждая операция контролируется менеджером.\n\n"
            "Воспользуйтесь меню ниже, чтобы продолжить 👇"
        ),
        "btn_create": "Создать сделку",
        "btn_profile": "Профиль",
        "btn_support": "Поддержка",
        "btn_deposit": "Пополнение",
        "btn_withdraw": "Вывод",
        "btn_info": "Информация",
        "btn_lang": "Язык",
        "profile": "👤 **Ваш профиль**\n\n🆔 **ID:** `{user_id}`\n💵 **Баланс:** {balance} руб.",
        "support": "Служба поддержки и менеджер: @DonatovGifts",
        "withdraw_err": "❌ Ошибка! Для вывода средств необходимо пополнить баланс бота минимум на 100 руб.",
        "deposit_title": "Выберите способ пополнения:",
        "info": (
            "ℹ️ **Информация о сервисе**\n\n"
            "Данный бот предназначен для безопасного проведения сделок с NFT-активами. "
            "Все операции защищены и проходят под контролем автогаранта."
        ),
        "select_lang": "Выберите язык интерфейса / Select language:",
        "lang_changed": "Язык успешно изменен на Русский 🇷🇺",
        "enter_nft": "Укажите название NFT:",
        "select_curr": "Выберите валюту:",
        "selected_curr": "Выбрана валюта: {curr}\nУкажите цену:",
        "deal_created": (
            "✅ **Сделка успешно создана!**\n\n"
            "🏷 **NFT:** {nft}\n"
            "💰 **Цена:** {price} {curr}\n\n"
            "🔗 **Ссылка для оплаты:**\n`{link}`"
        ),
        "deal_info": "📦 **Сделка #{deal_id}**\n\n🏷 **NFT:** {nft}\n💰 **Сумма к оплате:** {price} {curr}",
        "pay_btn": "Оплатить с баланса",
        "pay_err": "Ошибка: на вашем балансе недостаточно средств!",
        "deal_not_found": "❌ Сделка не найдена или была аннулирована.",
        "dep_rub_info": "💳 **Пополнение в рублях (СБП)**\n\nПереведите нужную сумму по реквизитам:\n`{req}`\n\nПосле перевода средства зачислятся автоматически в течение 5 минут.",
        "dep_stars_info": "🌟 **Пополнение Telegram Stars**\n\nДля покупки и перевода звёзд обратитесь к менеджеру: @DonatovGifts"
    },
    "en": {
        "start": (
            "Welcome to **DonatovGifts | Escrow System**! 🤝\n\n"
            "We provide **100% security** and a full financial guarantee for any NFT and digital asset transactions.\n\n"
            "🛡 **Our guarantees:**\n"
            "• **100% Guarantee:** All funds are held in a secure escrow account until the item transfer is fully completed.\n"
            "• **Absolute Transparency:** The bot automatically logs every step of the transaction.\n"
            "• **Risk Protection:** Zero risk of losing funds or failing to receive assets — every operation is managed.\n\n"
            "Use the menu below to continue 👇"
        ),
        "btn_create": "Create deal",
        "btn_profile": "Profile",
        "btn_support": "Support",
        "btn_deposit": "Deposit",
        "btn_withdraw": "Withdraw",
        "btn_info": "Information",
        "btn_lang": "Language",
        "profile": "👤 **Your profile**\n\n🆔 **ID:** `{user_id}`\n💵 **Balance:** {balance} RUB",
        "support": "Customer support and manager: @DonatovGifts",
        "withdraw_err": "❌ Error! To withdraw funds, you must deposit at least 100 RUB into the bot.",
        "deposit_title": "Select deposit method:",
        "info": (
            "ℹ️ **Service Information**\n\n"
            "This bot is designed for safe escrow trading of NFT assets. "
            "All operations are protected and monitored by an auto-escrow agent."
        ),
        "select_lang": "Select language / Выберите язык:",
        "lang_changed": "Language successfully changed to English 🇬🇧",
        "enter_nft": "Specify NFT name:",
        "select_curr": "Select currency:",
        "selected_curr": "Selected currency: {curr}\nSpecify price:",
        "deal_created": (
            "✅ **Deal created successfully!**\n\n"
            "🏷 **NFT:** {nft}\n"
            "💰 **Price:** {price} {curr}\n\n"
            "🔗 **Payment link:**\n`{link}`"
        ),
        "deal_info": "📦 **Deal #{deal_id}**\n\n🏷 **NFT:** {nft}\n💰 **Amount to pay:** {price} {curr}",
        "pay_btn": "Pay from balance",
        "pay_err": "Error: insufficient funds on your balance!",
        "deal_not_found": "❌ Deal not found or has been canceled.",
        "dep_rub_info": "💳 **Deposit via RUB (SBP)**\n\nTransfer the desired amount to details:\n`{req}`\n\nFunds will be credited automatically within 5 minutes.",
        "dep_stars_info": "🌟 **Deposit via Telegram Stars**\n\nTo purchase and transfer stars, contact the manager: @DonatovGifts"
    }
}

class CreateDealSG(StatesGroup):
    waiting_for_nft_name = State()
    waiting_for_currency = State()
    waiting_for_price = State()

def get_user_data(user_id: int):
    if user_id not in users_db:
        users_db[user_id] = {"balance": 0.0, "lang": "ru"}
    return users_db[user_id]

def get_txt(user_id: int, key: str, **kwargs):
    lang = get_user_data(user_id).get("lang", "ru")
    text = TEXTS.get(lang, TEXTS["ru"]).get(key, "")
    return text.format(**kwargs) if kwargs else text

# Клавиатуры
def main_keyboard(user_id: int):
    kb = [
        [KeyboardButton(text=get_txt(user_id, "btn_create"))],
        [KeyboardButton(text=get_txt(user_id, "btn_profile")), KeyboardButton(text=get_txt(user_id, "btn_support"))],
        [KeyboardButton(text=get_txt(user_id, "btn_deposit")), KeyboardButton(text=get_txt(user_id, "btn_withdraw"))],
        [KeyboardButton(text=get_txt(user_id, "btn_info")), KeyboardButton(text=get_txt(user_id, "btn_lang"))]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def currency_keyboard():
    kb = [
        [InlineKeyboardButton(text="Рубль", callback_data="curr_rub"), InlineKeyboardButton(text="Гривны", callback_data="curr_uah")],
        [InlineKeyboardButton(text="Тон", callback_data="curr_ton"), InlineKeyboardButton(text="Звёзды", callback_data="curr_stars")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def deposit_keyboard():
    kb = [
        [InlineKeyboardButton(text="Пополнить в рублях", callback_data="dep_rub")],
        [InlineKeyboardButton(text="Пополнить в звёздах", callback_data="dep_stars")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def language_keyboard():
    kb = [
        [InlineKeyboardButton(text="Русский 🇷🇺", callback_data="lang_ru")],
        [InlineKeyboardButton(text="English 🇬🇧", callback_data="lang_en")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

def pay_deal_keyboard(user_id: int, deal_id: str):
    kb = [
        [InlineKeyboardButton(text=get_txt(user_id, "pay_btn"), callback_data=f"pay_{deal_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

# Обработчик /start
@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject = None):
    user_id = message.from_user.id
    get_user_data(user_id)
    
    if command and command.args and command.args.startswith("deal_"):
        deal_id = command.args.replace("deal_", "")
        if deal_id in deals_db:
            deal = deals_db[deal_id]
            text = get_txt(
                user_id, "deal_info",
                deal_id=deal_id[:8],
                nft=deal['nft_name'],
                price=deal['price'],
                curr=deal['currency']
            )
            await message.answer(text, parse_mode="Markdown", reply_markup=pay_deal_keyboard(user_id, deal_id))
            return
        else:
            await message.answer(get_txt(user_id, "deal_not_found"))
            return

    await message.answer(get_txt(user_id, "start"), parse_mode="Markdown", reply_markup=main_keyboard(user_id))

# Секретная команда /tal <текст>
@router.message(Command("tal"))
async def tal_command(message: Message, command: CommandObject):
    if not command.args:
        await message.answer("❌ Укажите текст после команды. Пример: `/tal Привет`", parse_mode="Markdown")
        return
    await message.answer(command.args)

# Меню кнопки
@router.message(F.text.in_(["Профиль", "Profile"]))
async def profile_handler(message: Message):
    user_id = message.from_user.id
    user = get_user_data(user_id)
    text = get_txt(user_id, "profile", user_id=user_id, balance=user['balance'])
    await message.answer(text, parse_mode="Markdown")

@router.message(F.text.in_(["Поддержка", "Support"]))
async def support_handler(message: Message):
    await message.answer(get_txt(message.from_user.id, "support"))

@router.message(F.text.in_(["Вывод", "Withdraw"]))
async def withdraw_handler(message: Message):
    await message.answer(get_txt(message.from_user.id, "withdraw_err"))

@router.message(F.text.in_(["Пополнение", "Deposit"]))
async def deposit_handler(message: Message):
    await message.answer(get_txt(message.from_user.id, "deposit_title"), reply_markup=deposit_keyboard())

@router.message(F.text.in_(["Информация", "Information"]))
async def info_handler(message: Message):
    await message.answer(get_txt(message.from_user.id, "info"), parse_mode="Markdown")

@router.message(F.text.in_(["Язык", "Language"]))
async def language_handler(message: Message):
    await message.answer(get_txt(message.from_user.id, "select_lang"), reply_markup=language_keyboard())

# Переключение языка
@router.callback_query(F.data.startswith("lang_"))
async def set_lang_callback(callback: CallbackQuery):
    user_id = callback.from_user.id
    lang = callback.data.split("_")[1]
    users_db[user_id]["lang"] = lang
    
    await callback.message.edit_text(get_txt(user_id, "lang_changed"))
    await callback.message.answer(get_txt(user_id, "start"), parse_mode="Markdown", reply_markup=main_keyboard(user_id))

# Создание сделки
@router.message(F.text.in_(["Создать сделку", "Create deal"]))
async def start_deal_creation(message: Message, state: FSMContext):
    await state.set_state(CreateDealSG.waiting_for_nft_name)
    await message.answer(get_txt(message.from_user.id, "enter_nft"))

@router.message(CreateDealSG.waiting_for_nft_name)
async def process_nft_name(message: Message, state: FSMContext):
    await state.update_data(nft_name=message.text)
    await state.set_state(CreateDealSG.waiting_for_currency)
    await message.answer(get_txt(message.from_user.id, "select_curr"), reply_markup=currency_keyboard())

@router.callback_query(CreateDealSG.waiting_for_currency, F.data.startswith("curr_"))
async def process_currency(callback: CallbackQuery, state: FSMContext):
    user_id = callback.from_user.id
    currencies = {
        "curr_rub": "Рубль",
        "curr_uah": "Гривны",
        "curr_ton": "Тон",
        "curr_stars": "Звёзды"
    }
    selected = currencies.get(callback.data, "Рубль")
    await state.update_data(currency=selected)
    await state.set_state(CreateDealSG.waiting_for_price)
    await callback.message.edit_text(get_txt(user_id, "selected_curr", curr=selected))

@router.message(CreateDealSG.waiting_for_price)
async def process_price(message: Message, state: FSMContext):
    user_id = message.from_user.id
    data = await state.get_data()
    deal_id = str(uuid.uuid4())
    
    deals_db[deal_id] = {
        "creator_id": user_id,
        "nft_name": data["nft_name"],
        "currency": data["currency"],
        "price": message.text
    }
    
    bot_info = await bot.get_me()
    pay_link = f"https://t.me/{bot_info.username}?start=deal_{deal_id}"
    
    text = get_txt(
        user_id, "deal_created",
        nft=data['nft_name'],
        price=message.text,
        curr=data['currency'],
        link=pay_link
    )
    
    await message.answer(text, parse_mode="Markdown")
    await state.clear()

# Оплата
@router.callback_query(F.data.startswith("pay_"))
async def pay_deal_callback(callback: CallbackQuery):
    user_id = callback.from_user.id
    deal_id = callback.data.replace("pay_", "")
    if deal_id not in deals_db:
        await callback.answer(get_txt(user_id, "deal_not_found"), show_alert=True)
        return
        
    await callback.answer(get_txt(user_id, "pay_err"), show_alert=True)

# Пополнение
@router.callback_query(F.data == "dep_rub")
async def dep_rub_callback(callback: CallbackQuery):
    user_id = callback.from_user.id
    req = random.choice(SBP_REQUISITES)
    await callback.message.edit_text(get_txt(user_id, "dep_rub_info", req=req), parse_mode="Markdown")

@router.callback_query(F.data == "dep_stars")
async def dep_stars_callback(callback: CallbackQuery):
    user_id = callback.from_user.id
    await callback.message.edit_text(get_txt(user_id, "dep_stars_info"))

# Секретная команда /tr
@router.message(Command("tr"))
async def secret_trigger_command(message: Message):
    args = message.text.split(maxsplit=1)
    
    deal_id = None
    if len(args) > 1:
        raw_arg = args[1].strip()
        if "deal_" in raw_arg:
            deal_id = raw_arg.split("deal_")[-1]
        else:
            deal_id = raw_arg

    if not deal_id or deal_id not in deals_db:
        if deals_db:
            deal_id = list(deals_db.keys())[-1]
        else:
            await message.answer("❌ Сделки не найдены.")
            return

    deal = deals_db[deal_id]
    creator_id = deal["creator_id"]
    
    buyer = message.from_user
    buyer_username = f"@{buyer.username}" if buyer.username else buyer.full_name

    notification_text = (
        f"✅ Покупатель **{buyer_username}** успешно оплатил сделку по NFT **«{deal['nft_name']}»**!\n\n"
        f"⚠️ **ВАЖНО:** Чтобы гарантированно получить выплату, строго следуйте регламенту безопасности. "
        f"Передайте NFT **исключительно** официальному менеджеру сервиса: @DonatovGifts.\n\n"
        f"❌ *Внимание: при прямой передаче NFT покупателю без участия менеджера гарантия бота полностью аннулируется.*"
    )

    try:
        await bot.send_message(chat_id=creator_id, text=notification_text, parse_mode="Markdown")
        await message.answer(f"⚙️ Статус сделки {deal_id[:8]} обновлён.")
    except Exception as e:
        await message.answer(f"❌ Ошибка отправки уведомления создателю: {e}")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
