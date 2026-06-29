"""Configurazione letta dall'ambiente (o da .env in sviluppo)."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.environ["BOT_TOKEN"]          # KeyError → fail fast, messaggio chiaro
DB_PATH: Path = Path(os.getenv("DB_PATH", "quantomanca_bo_bot.db"))