from .bot import build_app


def main() -> None:
    build_app().run_polling(drop_pending_updates=True)