CAMERA_CATALOG = {
    "action_4k": {
        "name": "Екшен-камера 4K Pro",
        "description": "Компактна камера для активного відпочинку. 4K/60fps, вбудована стабілізація, водонепроникна до 30 м.",
        "price_minor": 589900,
    },
    "dashcam_pro": {
        "name": "Відеореєстратор DashCam Pro",
        "description": "Реєстратор з подвійною камерою, GPS-маршрутизатором, нічним баченням і хмарним сховищем.",
        "price_minor": 349900,
    },
    "ip_dome_hd": {
        "name": "IP-камера Dome HD 2MP",
        "description": "Купольна IP-камера 1080p, PoE, ІЧ-підсвітка 30 м, захист IP67 для вуличного монтажу.",
        "price_minor": 249900,
    },
    "ptz_outdoor_5mp": {
        "name": "PTZ-камера Outdoor 5MP",
        "description": "Поворотна вулична камера, 5x оптичний зум, ІЧ до 50 м, підтримка ONVIF та AI-аналітика.",
        "price_minor": 869900,
    },
    "body_cam": {
        "name": "Нагрудна камера BodyCam",
        "description": "Камера для поліції, охорони, мотоциклістів. GPS, 12 год запису, 64 ГБ вбудованої пам'яті.",
        "price_minor": 479900,
    },
    "mini_spy": {
        "name": "Міні-камера SpyCam HD",
        "description": "Прихована камера 1080p з детектором руху, магнітним кріпленням і записом на micro-SD.",
        "price_minor": 189900,
    },
}

# Backward-compatible alias (used by some legacy references)
SUSHI_MENU = CAMERA_CATALOG

TOPUP_OPTIONS = [10000, 25000, 50000]


def format_money(amount_minor: int, currency: str = "UAH") -> str:
    return f"{amount_minor / 100:.2f} {currency}"