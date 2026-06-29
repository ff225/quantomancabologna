"""Client asincrono per il web service HelloBus di TPER.

Separazione di responsabilità:
  fetch_raw()      → rete, raises HelloBusError
  query_hellobus() → fetch_raw + parse, interfaccia pubblica per bot e poller
"""
from __future__ import annotations

import httpx

from .models import Passaggio
from .parser import parse_hellobus

_ENDPOINT = (
    "https://hellobuswsweb.tper.it/web-services/hello-bus.asmx/QueryHellobus"
)

# Timeout distinti: connessione (5s) e lettura (10s).
# La rete TPER è pubblica e a volte lenta; 10s di lettura è conservativo ma safe.
_TIMEOUT = httpx.Timeout(connect=5.0, read=10.0, write=5.0, pool=5.0)


class HelloBusError(Exception):
    """Errore nella comunicazione con il web service HelloBus."""


async def fetch_raw(
    fermata: str,
    linea: str,
    client: httpx.AsyncClient,
) -> str:
    """GET su HelloBus, restituisce il body grezzo.

    Separato da query_hellobus() per permettere l'iniezione del client nei test.
    Raises: HelloBusError per timeout, HTTP error, o errore di rete.
    """
    params = {"fermata": fermata, "linea": linea, "oraHHMM": ""}
    try:
        r = await client.get(_ENDPOINT, params=params)
        r.raise_for_status()
    except httpx.TimeoutException as exc:
        raise HelloBusError(f"Timeout (fermata={fermata!r})") from exc
    except httpx.HTTPStatusError as exc:
        raise HelloBusError(
            f"HTTP {exc.response.status_code} (fermata={fermata!r})"
        ) from exc
    except httpx.RequestError as exc:
        raise HelloBusError(f"Errore di rete: {exc}") from exc
    return r.text


async def query_hellobus(
    fermata: str,
    linea: str = "",
) -> list[Passaggio]:
    """Interfaccia pubblica: interroga HelloBus e restituisce i Passaggio parsati.

    Modalità live: oraHHMM="" (gestito in fetch_raw).
    Questo massimizza le risposte DaSatellite rispetto al passaggio di un orario.
    Raises: HelloBusError propagata da fetch_raw.
    """
    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        raw = await fetch_raw(fermata, linea, client)
    return parse_hellobus(raw)