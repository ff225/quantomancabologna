"""Modello dati condiviso: il contratto che il parser produce e bot/poller consumano."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from enum import Enum


class Stato(Enum):
    DA_SATELLITE = "satellite"    # rilevamento GPS live -> usabile per la puntualita'
    PREVISTO = "previsto"         # forecast, non confermato da un fix attuale
    PROGRAMMATO = "programmato"   # solo orario di tabella (ipotizzato, da verificare sul campo)
    SCONOSCIUTO = "sconosciuto"   # segmento non riconosciuto -> fallback, vedi raw


@dataclass
class Passaggio:
    linea: str            # etichetta intera, mai decomposta: "27A", "81/91", "A", "T1"
    orario: time | None   # None solo per i segmenti SCONOSCIUTO
    stato: Stato
    bus_id: str | None    # "6915" se presente, altrimenti None
    pedana: bool          # True se "CON PEDANA"
    raw: str              # segmento originale, per debug e fallback