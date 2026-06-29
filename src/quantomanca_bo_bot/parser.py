"""Parsing della risposta HelloBus in una lista di Passaggio.

Puro e sincrono: nessun I/O, nessuna rete. Formato osservato di un passaggio:
    <linea> <stato> <HH:MM> (Bus<numero> [CON PEDANA])
passaggi separati da ", ", busta prefissata da "TperHellobus:".
"""
from __future__ import annotations

import re
from datetime import datetime

from .models import Passaggio, Stato

_STATI = {
    "DaSatellite": Stato.DA_SATELLITE,
    "Previsto": Stato.PREVISTO,
    "Programmato": Stato.PROGRAMMATO,
}

# "linea" = tutto cio' che precede la parola di stato -> mai decomposta.
_SEGMENTO = re.compile(
    r"^(?P<linea>.+?)\s+"
    r"(?P<stato>DaSatellite|Previsto|Programmato)\s+"
    r"(?P<ora>\d{1,2}:\d{2})"
    r"(?:\s+\((?P<info>[^)]*)\))?$"
)

_BUS = re.compile(r"Bus(\d+)", re.IGNORECASE)
_ENVELOPE = re.compile(r"<string[^>]*>(.*?)</string>", re.IGNORECASE | re.DOTALL)
_PREFISSO = re.compile(r"^TperHellobus:\s*")
_ORA_RIFERIMENTO = re.compile(r"^\(x\d{1,2}:\d{2}\)\s*")  # es. "(x11:23) " dalle query con orario


def _payload(testo: str) -> str:
    """Scarta l'involucro XML (se c'e'), il prefisso e l'eventuale ora di riferimento."""
    m = _ENVELOPE.search(testo)
    grezzo = (m.group(1) if m else testo).strip()
    grezzo = _PREFISSO.sub("", grezzo)
    grezzo = _ORA_RIFERIMENTO.sub("", grezzo)
    return grezzo.strip()


def _passaggio(segmento: str) -> Passaggio:
    m = _SEGMENTO.match(segmento)
    if not m:
        return Passaggio(segmento, None, Stato.SCONOSCIUTO, None, False, segmento)
    info = m.group("info") or ""
    bus = _BUS.search(info)
    return Passaggio(
        linea=m.group("linea").strip(),
        orario=datetime.strptime(m.group("ora"), "%H:%M").time(),
        stato=_STATI[m.group("stato")],
        bus_id=bus.group(1) if bus else None,
        pedana="CON PEDANA" in info.upper(),
        raw=segmento,
    )


def parse_hellobus(testo: str) -> list[Passaggio]:
    """Risposta HelloBus -> lista di Passaggio.

    Lista vuota solo se il payload e' vuoto. I segmenti non riconosciuti
    diventano Passaggio con stato SCONOSCIUTO (mai un'eccezione).
    """
    payload = _payload(testo)
    if not payload:
        return []
    return [_passaggio(s.strip()) for s in payload.split(", ") if s.strip()]