from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup, WebAppInfo

from app.catalog import CAMERA_CATALOG, TOPUP_OPTIONS
from app.config import Settings


def main_menu_keyboard(settings: Settings) -> ReplyKeyboardMarkup:
    web_button = (
        KeyboardButton(text="Відкрити Web App", web_app=WebAppInfo(url=settings.webapp_url))
        if settings.webapp_url
        else KeyboardButton(text="Веб-додаток")
    )
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="Каталог камер"), KeyboardButton(text="Погода"), KeyboardButton(text="Курси валют")],
            [KeyboardButton(text="Реєстрація"), KeyboardButton(text="Баланс"), KeyboardButton(text="Поповнити")],
            [web_button, KeyboardButton(text="Допомога"), KeyboardButton(text="Про бота")],
        ],
        resize_keyboard=True,
    )


def camera_catalog_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=item["name"], callback_data=f"order:{code}")]
        for code, item in CAMERA_CATALOG.items()
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def quantity_keyboard(item_code: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="1 одиниця", callback_data=f"qty:{item_code}:1")],
            [InlineKeyboardButton(text="2 одиниці", callback_data=f"qty:{item_code}:2")],
            [InlineKeyboardButton(text="3 одиниці", callback_data=f"qty:{item_code}:3")],
        ]
    )


def topup_keyboard() -> InlineKeyboardMarkup:
    rows = []
    for amount_minor in TOPUP_OPTIONS:
        rows.append([
            InlineKeyboardButton(text=f"Поповнити на {amount_minor / 100:.0f}", callback_data=f"topup:{amount_minor}")
        ])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def web_link_keyboard(web_url: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Відкрити сторінку", url=web_url)]]
    )