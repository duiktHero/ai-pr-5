from __future__ import annotations

import logging
from uuid import uuid4

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import CallbackQuery, ErrorEvent, LabeledPrice, Message, PreCheckoutQuery

from app.catalog import CAMERA_CATALOG, format_money
from app.config import Settings
from app.database import init_database
from app.keyboards import main_menu_keyboard, quantity_keyboard, camera_catalog_keyboard, topup_keyboard, web_link_keyboard
from app.repository import Repository
from app.services import fetch_exchange_rates, fetch_weather


LOGGER = logging.getLogger(__name__)


def _help_text(web_url: str) -> str:
    web_line = f"/webapp - відкрити веб-застосунок\nURL: {web_url}" if web_url else "/webapp - показати адресу веб-застосунку"
    return (
        "Доступні команди:\n"
        "/start - головне меню\n"
        "/help - список команд\n"
        "/info - інформація про бота\n"
        "/register - зареєструвати користувача\n"
        "/balance - переглянути баланс\n"
        "/topup - поповнення через Telegram Payments\n"
        "/weather - поточна погода\n"
        "/rates - курси валют\n"
        "/menu - меню суші\n"
        f"{web_line}"
    )


def _info_text(settings: Settings) -> str:
    return (
        f"{settings.shop_name} \u2014 навчальний Telegram-бот на Aiogram 3.\n\n"
        "Реалізовано:\n"
        "- базові команди і текстові відповіді;\n"
        "- обробка фото та документів;\n"
        "- inline/reply кнопки;\n"
        "- погода та курси валют через зовнішні API;\n"
        "- SQLite база користувачів, замовлень і платежів;\n"
        "- поповнення балансу через Telegram Payments;\n"
        "- інтегрований Flask Web App з CRUD, API й авторизацією."
    )


def create_bot_dispatcher(settings: Settings) -> tuple[Bot, Dispatcher]:
    init_database(settings.database_url)
    repository = Repository(settings.encryption_key)

    bot = Bot(token=settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = Dispatcher()
    router = Router()
    dispatcher.include_router(router)

    async def send_balance(message: Message) -> None:
        profile = repository.get_user_profile(message.from_user.id)
        if profile is None:
            await message.answer("Спочатку зареєструйтесь через /register або кнопку 'Реєстрація'.")
            return
        await message.answer(
            "Ваш профіль:\n"
            f"Ім'я: {profile['full_name']}\n"
            f"Username: @{profile['username']}\n"
            f"Баланс: {format_money(int(profile['balance_minor']), settings.payment_currency)}"
        )

    @router.message(CommandStart())
    async def start_handler(message: Message) -> None:
        repository.register_telegram_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        welcome_text = (
            f"Вітаю у {settings.shop_name}.\n\n"
            "Через кнопки нижче можна переглянути каталог камер, зробити замовлення, перевірити API, баланс, оплату та Web App."
        )
        await message.answer(welcome_text, reply_markup=main_menu_keyboard(settings))

    @router.message(Command("help"))
    async def help_handler(message: Message) -> None:
        await message.answer(_help_text(settings.webapp_url or settings.local_web_url))

    @router.message(Command("info"))
    async def info_handler(message: Message) -> None:
        await message.answer(_info_text(settings))

    @router.message(Command("register"))
    async def register_handler(message: Message) -> None:
        created, _ = repository.register_telegram_user(
            telegram_id=message.from_user.id,
            username=message.from_user.username,
            full_name=message.from_user.full_name,
        )
        answer = "Реєстрацію завершено. Дані користувача збережені в БД." if created else "Ваш профіль оновлено в БД."
        await message.answer(answer)
        await send_balance(message)

    @router.message(Command("balance"))
    async def balance_handler(message: Message) -> None:
        await send_balance(message)

    @router.message(Command("topup"))
    async def topup_handler(message: Message) -> None:
        await message.answer("Оберіть суму поповнення:", reply_markup=topup_keyboard())

    @router.message(Command("weather"))
    async def weather_handler(message: Message) -> None:
        weather_text = await fetch_weather(settings.default_city, settings.openweather_api_key)
        await message.answer(weather_text)

    @router.message(Command("rates"))
    async def rates_handler(message: Message) -> None:
        rates_text = await fetch_exchange_rates(settings.exchangerate_api_key, settings.currency_base)
        await message.answer(rates_text)

    @router.message(Command("catalog"))
    async def menu_handler(message: Message) -> None:
        await message.answer("Оберіть камеру з каталогу:", reply_markup=camera_catalog_keyboard())

    @router.message(Command("webapp"))
    async def webapp_handler(message: Message) -> None:
        web_url = settings.webapp_url or settings.local_web_url
        await message.answer(
            f"Веб-застосунок доступний за адресою: {web_url}",
            reply_markup=web_link_keyboard(web_url),
        )

    @router.message(F.text == "Каталог камер")
    async def menu_button_handler(message: Message) -> None:
        await menu_handler(message)

    @router.message(F.text == "Погода")
    async def weather_button_handler(message: Message) -> None:
        await weather_handler(message)

    @router.message(F.text == "Курси валют")
    async def rates_button_handler(message: Message) -> None:
        await rates_handler(message)

    @router.message(F.text == "Реєстрація")
    async def register_button_handler(message: Message) -> None:
        await register_handler(message)

    @router.message(F.text == "Баланс")
    async def balance_button_handler(message: Message) -> None:
        await balance_handler(message)

    @router.message(F.text == "Поповнити")
    async def topup_button_handler(message: Message) -> None:
        await topup_handler(message)

    @router.message(F.text == "Допомога")
    async def help_button_handler(message: Message) -> None:
        await help_handler(message)

    @router.message(F.text == "Про бота")
    async def info_button_handler(message: Message) -> None:
        await info_handler(message)

    @router.message(F.text.in_({"Веб-додаток", "Відкрити Web App"}))
    async def web_button_handler(message: Message) -> None:
        await webapp_handler(message)

    @router.message(F.photo)
    async def photo_handler(message: Message) -> None:
        await message.answer(
            "Фото отримано. Надішліть фото камери, яку хочете придбати, і консультант підбере найкращий аналог."
        )

    @router.message(F.document | F.video)
    async def media_handler(message: Message) -> None:
        await message.answer("Медіафайл отримано. Бот коректно обробляє не лише текст, а й інші типи вкладень.")

    @router.callback_query(F.data.startswith("order:"))
    async def choose_quantity_handler(callback: CallbackQuery) -> None:
        item_code = callback.data.split(":", maxsplit=1)[1]
        camera = CAMERA_CATALOG[item_code]
        await callback.message.answer(
            f"{camera['name']}\n"
            f"Опис: {camera['description']}\n"
            f"Ціна: {format_money(camera['price_minor'])}\n\n"
            "Оберіть кількість:",
            reply_markup=quantity_keyboard(item_code),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("qty:"))
    async def order_handler(callback: CallbackQuery) -> None:
        _, item_code, qty_value = callback.data.split(":")
        quantity = int(qty_value)
        repository.register_telegram_user(
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name,
        )
        order = repository.create_order(callback.from_user.id, item_code, quantity)
        await callback.message.answer(
            "Замовлення створено.\n"
            f"Камера: {order.item_name}\n"
            f"Кількість: {order.quantity}\n"
            f"Сума: {format_money(order.total_minor)}\n"
            "Статус: передано менеджеру магазину."
        )
        await callback.answer("Замовлення збережено")

    @router.callback_query(F.data.startswith("topup:"))
    async def topup_callback_handler(callback: CallbackQuery) -> None:
        if not settings.payment_provider_token:
            await callback.message.answer("PAYMENT_PROVIDER_TOKEN не задано. Додайте його у .env для роботи /topup.")
            await callback.answer()
            return

        repository.register_telegram_user(
            telegram_id=callback.from_user.id,
            username=callback.from_user.username,
            full_name=callback.from_user.full_name,
        )
        amount_minor = int(callback.data.split(":", maxsplit=1)[1])
        payload = f"topup-{callback.from_user.id}-{uuid4().hex}"
        repository.create_payment(callback.from_user.id, payload, amount_minor, settings.payment_currency)
        await bot.send_invoice(
            chat_id=callback.from_user.id,
            title=f"Поповнення балансу {settings.shop_name}",
            description="Навчальна оплата через Telegram Payments",
            payload=payload,
            provider_token=settings.payment_provider_token,
            currency=settings.payment_currency,
            prices=[LabeledPrice(label="Поповнення балансу", amount=amount_minor)],
            start_parameter="camera-balance-topup",
        )
        await callback.answer()

    @router.pre_checkout_query()
    async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery) -> None:
        await pre_checkout_query.answer(ok=True)

    @router.message(F.successful_payment)
    async def successful_payment_handler(message: Message) -> None:
        payment = repository.mark_payment_success(
            payload=message.successful_payment.invoice_payload,
            provider_payment_charge_id=message.successful_payment.provider_payment_charge_id,
            telegram_payment_charge_id=message.successful_payment.telegram_payment_charge_id,
        )
        if payment is None:
            await message.answer("Платіж підтверджено Telegram, але транзакцію не знайдено в локальній БД.")
            return
        await message.answer(
            "Платіж успішний. Баланс оновлено.\n"
            f"Зараховано: {format_money(payment.amount_minor, payment.currency)}"
        )
        await send_balance(message)

    @router.message(F.text)
    async def text_handler(message: Message) -> None:
        text = message.text.lower()
        if "доставка" in text or "кур'єр" in text:
            await message.answer("Доставка здійснюється щодня з 10:00 до 20:00 по місту.")
            return
        if "камер" in text or "відео" in text:
            await message.answer("Щоб оформити замовлення, натисніть ‘Каталог камер’ і оберіть модель.")
            return
        if "привіт" in text:
            await message.answer("Вітаю! Я допоможу підібрати ідеальну відеокамеру, перевірити API та протестувати Web App.")
            return
        await message.answer(
            "Повідомлення отримано. Для демонстрації скористайтесь кнопками меню або командами /help та /catalog."
        )

    @router.error()
    async def error_handler(event: ErrorEvent) -> bool:
        LOGGER.exception("Bot error: %s", event.exception)
        if isinstance(event.update.event, Message):
            await event.update.event.answer("Сталася помилка під час обробки запиту. Спробуйте ще раз.")
        return True

    return bot, dispatcher