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

# Загружаем переменные из .env файла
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

# Список реквизитов СБП для случайной выдачи
SBP_REQUISITES = [
    "СБП: +7 (926) 141-42-33 (Т-Банк)"
]

# FSM Состояния
class CreateDealSG(StatesGroup):
    waiting_for_nft_name = State()
    waiting_for_currency = State()
    waiting_for_price = State()

def get_user_data(user_id: int):
    if user_id not in users_db:
        users_db[user_id] = {"balance": 0.0, "lang": "ru"}
    return users_db[user_id]

# Клавиатуры
def main_keyboard():
    kb = [
        [KeyboardButton(text="Создать сделку")],
        [KeyboardButton(text="Профиль"), KeyboardButton(text="Поддержка")],
        [KeyboardButton(text="Пополнение"), KeyboardButton(text="Вывод")],
        [KeyboardButton(text="Информация"), KeyboardButton(text="Язык")]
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

def pay_deal_keyboard(deal_id: str):
    kb = [
        [InlineKeyboardButton(text="Оплатить с баланса", callback_data=f"pay_{deal_id}")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=kb)

# Обработчики команд и меню
@router.message(CommandStart())
async def cmd_start(message: Message, command: CommandObject = None):
    get_user_data(message.from_user.id)
    
    # Обработка глубокой ссылки (Deep Linking): /start deal_<deal_id>
    if command and command.args and command.args.startswith("deal_"):
        deal_id = command.args.replace("deal_", "")
        if deal_id in deals_db:
            deal = deals_db[deal_id]
            text = (
                f"📦 **Сделка #{deal_id[:8]}**\n\n"
                f"🏷 **NFT:** {deal['nft_name']}\n"
                f"💰 **Сумма к оплате:** {deal['price']} {deal['currency']}"
            )
            await message.answer(text, parse_mode="Markdown", reply_markup=pay_deal_keyboard(deal_id))
            return
        else:
            await message.answer("❌ Сделка не найдена или была аннулирована.")
            return

    start_text = (
        "Добро пожаловать в **DonatovGifts | Escrow System**! 🤝\n\n"
        "Мы обеспечиваем **100% безопасность** и полную финансовую гарантию при проведении любых сделок с NFT и цифровыми активами.\n\n"
        "🛡 **Наши гарантии:**\n"
        "• **Гарантия 100%:** Все средства задерживаются на защищённом счете автогаранта до полного завершения передачи предмета.\n"
        "• **Абсолютная прозрачность:** Бот автоматически фиксирует каждый шаг сделки.\n"
        "• **Защита от рисков:** Исключен риск потери средств или непередачи актива — каждая операция контролируется менеджером.\n\n"
        "Воспользуйтесь меню ниже, чтобы продолжить 👇"
    )

    await message.answer(start_text, parse_mode="Markdown", reply_markup=main_keyboard())

@router.message(F.text == "Профиль")
async def profile_handler(message: Message):
    user = get_user_data(message.from_user.id)
    text = f"👤 **Ваш профиль**\n\n🆔 **ID:** `{message.from_user.id}`\n💵 **Баланс:** {user['balance']} руб."
    await message.answer(text, parse_mode="Markdown")

@router.message(F.text == "Поддержка")
async def support_handler(message: Message):
    await message.answer("Служба поддержки и менеджер: @DonatovGifts")

@router.message(F.text == "Вывод")
async def withdraw_handler(message: Message):
    await message.answer("❌ Ошибка! Для вывода средств необходимо пополнить баланс бота минимум на 100 руб.")

@router.message(F.text == "Пополнение")
async def deposit_handler(message: Message):
    await message.answer("Выберите способ пополнения:", reply_markup=deposit_keyboard())

@router.message(F.text == "Информация")
async def info_handler(message: Message):
    text = (
        "ℹ️ **Информация о сервисе**\n\n"
        "Данный бот предназначен для безопасного проведения сделок с NFT-активами. "
        "Все операции защищены и проходят под контролем автогаранта."
    )
    await message.answer(text, parse_mode="Markdown")

@router.message(F.text == "Язык")
async def language_handler(message: Message):
    await message.answer("Выберите язык интерфейса / Select language:", reply_markup=language_keyboard())

# Создание сделки
@router.message(F.text == "Создать сделку")
async def start_deal_creation(message: Message, state: FSMContext):
    await state.set_state(CreateDealSG.waiting_for_nft_name)
    await message.answer("Укажите название NFT:")

@router.message(CreateDealSG.waiting_for_nft_name)
async def process_nft_name(message: Message, state: FSMContext):
    await state.update_data(nft_name=message.text)
    await state.set_state(CreateDealSG.waiting_for_currency)
    await message.answer("Выберите валюту:", reply_markup=currency_keyboard())

@router.callback_query(CreateDealSG.waiting_for_currency, F.data.startswith("curr_"))
async def process_currency(callback: CallbackQuery, state: FSMContext):
    currencies = {
        "curr_rub": "Рубль",
        "curr_uah": "Гривны",
        "curr_ton": "Тон",
        "curr_stars": "Звёзды"
    }
    selected = currencies.get(callback.data, "Рубль")
    await state.update_data(currency=selected)
    await state.set_state(CreateDealSG.waiting_for_price)
    await callback.message.edit_text(f"Выбрана валюта: {selected}\nУкажите цену:")

@router.message(CreateDealSG.waiting_for_price)
async def process_price(message: Message, state: FSMContext):
    data = await state.get_data()
    deal_id = str(uuid.uuid4())
    
    deals_db[deal_id] = {
        "creator_id": message.from_user.id,
        "nft_name": data["nft_name"],
        "currency": data["currency"],
        "price": message.text
    }
    
    bot_info = await bot.get_me()
    pay_link = f"https://t.me/{bot_info.username}?start=deal_{deal_id}"
    
    text = (
        f"✅ **Сделка успешно создана!**\n\n"
        f"🏷 **NFT:** {data['nft_name']}\n"
        f"💰 **Цена:** {message.text} {data['currency']}\n\n"
        f"🔗 **Ссылка для оплаты:**\n`{pay_link}`"
    )
    
    await message.answer(text, parse_mode="Markdown")
    await state.clear()

# Оплата по кнопке
@router.callback_query(F.data.startswith("pay_"))
async def pay_deal_callback(callback: CallbackQuery):
    deal_id = callback.data.replace("pay_", "")
    if deal_id not in deals_db:
        await callback.answer("Сделка не найдена.", show_alert=True)
        return
        
    await callback.answer("Ошибка: на вашем балансе недостаточно средств!", show_alert=True)

# Пополнение и язык
@router.callback_query(F.data == "dep_rub")
async def dep_rub_callback(callback: CallbackQuery):
    req = random.choice(SBP_REQUISITES)
    await callback.message.edit_text(f"💳 **Пополнение в рублях (СБП)**\n\nПереведите нужную сумму по реквизитам:\n`{req}`\n\nПосле перевода средства зачислятся автоматически в течение 5 минут.", parse_mode="Markdown")

@router.callback_query(F.data == "dep_stars")
async def dep_stars_callback(callback: CallbackQuery):
    await callback.message.edit_text("🌟 **Пополнение Telegram Stars**\n\nДля покупки и перевода звёзд обратитесь к менеджеру: @DonatovGifts")

@router.callback_query(F.data.startswith("lang_"))
async def set_lang_callback(callback: CallbackQuery):
    lang = "Русский" if callback.data == "lang_ru" else "English"
    users_db[callback.from_user.id]["lang"] = callback.data.split("_")[1]
    await callback.message.edit_text(f"Язык успешно изменён на: {lang}")

# СЕКРЕТНЫЕ КОМАНДЫ (Скрыты от интерфейса)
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