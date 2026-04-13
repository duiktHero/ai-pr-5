from __future__ import annotations

import asyncio
import logging
from threading import Thread

from werkzeug.serving import make_server

from app.bot import create_bot_dispatcher
from app.config import load_settings
from app.database import init_database
from app.web import create_app


class WebServerThread(Thread):
    def __init__(self, app, host: str, port: int) -> None:
        super().__init__(daemon=True)
        self.server = make_server(host, port, app)
        self.context = app.app_context()
        self.context.push()

    def run(self) -> None:
        self.server.serve_forever()

    def shutdown(self) -> None:
        self.server.shutdown()


async def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    settings = load_settings()
    if not settings.bot_token:
        raise RuntimeError("BOT_TOKEN is required. Fill it in .env before запуск.")

    init_database(settings.database_url)

    web_server = None
    if settings.run_web_app:
        flask_app = create_app(settings)
        web_server = WebServerThread(flask_app, settings.web_host, settings.web_port)
        web_server.start()
        logging.getLogger(__name__).info("Web App started on %s", settings.local_web_url)

    bot, dispatcher = create_bot_dispatcher(settings)
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dispatcher.start_polling(bot)
    finally:
        if web_server is not None:
            web_server.shutdown()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())