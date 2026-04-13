from __future__ import annotations

import logging

import aiohttp


LOGGER = logging.getLogger(__name__)


async def fetch_weather(city: str, api_key: str) -> str:
    if not api_key:
        return "API-ключ OpenWeatherMap не задано у .env"

    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": api_key, "units": "metric", "lang": "uk"}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=20) as response:
                if response.status != 200:
                    return "Не вдалося отримати погоду. Перевірте ключ або назву міста."
                payload = await response.json()
    except aiohttp.ClientError as exc:
        LOGGER.exception("Weather API error: %s", exc)
        return "Помилка під час звернення до сервісу погоди."

    main_data = payload.get("main", {})
    weather = payload.get("weather", [{}])[0]
    wind = payload.get("wind", {})
    return (
        f"Погода у місті {payload.get('name', city)}:\n"
        f"Стан: {weather.get('description', 'невідомо').capitalize()}\n"
        f"Температура: {main_data.get('temp', '—')}°C\n"
        f"Відчувається як: {main_data.get('feels_like', '—')}°C\n"
        f"Вологість: {main_data.get('humidity', '—')}%\n"
        f"Вітер: {wind.get('speed', '—')} м/с"
    )


async def fetch_exchange_rates(api_key: str, base_currency: str = "UAH") -> str:
    if not api_key:
        return "API-ключ ExchangeRate не задано у .env"

    url = f"https://v6.exchangerate-api.com/v6/{api_key}/latest/{base_currency}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=20) as response:
                if response.status != 200:
                    return "Не вдалося отримати курси валют. Перевірте ключ API."
                payload = await response.json()
    except aiohttp.ClientError as exc:
        LOGGER.exception("Currency API error: %s", exc)
        return "Помилка під час звернення до сервісу валют."

    if payload.get("result") != "success":
        return "Сервіс валют повернув помилку."

    rates = payload.get("conversion_rates", {})
    usd = rates.get("USD")
    eur = rates.get("EUR")
    pln = rates.get("PLN")
    return (
        f"Курси валют відносно {base_currency}:\n"
        f"USD: {usd}\n"
        f"EUR: {eur}\n"
        f"PLN: {pln}"
    )