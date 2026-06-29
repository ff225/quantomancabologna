"""Test del client HelloBus con MockTransport (niente rete reale)."""
import pytest
import httpx

from quantomanca_bo_bot.client import fetch_raw, HelloBusError
from quantomanca_bo_bot.models import Stato

# Campione reale catturato dalla query live
XML_LIVE = (
    '<?xml version="1.0" encoding="utf-8"?>'
    '<string xmlns="https://hellobuswsweb.tper.it/web-services/hellobus.asmx">'
    "TperHellobus: 27B Previsto 11:47 (Bus6915 CON PEDANA), "
    "27A DaSatellite 11:59 (Bus6914 CON PEDANA)"
    "</string>"
)


def _client(body: str, status: int = 200) -> httpx.AsyncClient:
    """Costruisce un AsyncClient con transport finto, senza toccare la rete."""
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(status, text=body)
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_fetch_raw_restituisce_body():
    async with _client(XML_LIVE) as c:
        raw = await fetch_raw("4022", "27", c)
    assert "TperHellobus" in raw


async def test_parametri_query_string():
    """Verifica che fermata, linea e oraHHMM='' siano nella query string."""
    catturata: dict[str, str] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        catturata["url"] = str(request.url)
        return httpx.Response(200, text=XML_LIVE)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
        await fetch_raw("4022", "27", c)

    url = catturata["url"]
    assert "fermata=4022" in url
    assert "linea=27" in url
    assert "oraHHMM=" in url          # modalità live: deve essere presente e vuoto


async def test_http_error_solleva_hellobuserror():
    async with _client("", status=503) as c:
        with pytest.raises(HelloBusError, match="HTTP 503"):
            await fetch_raw("4022", "27", c)


async def test_timeout_solleva_hellobuserror():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.TimeoutException("simulato", request=request)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
        with pytest.raises(HelloBusError, match="Timeout"):
            await fetch_raw("4022", "27", c)


async def test_integrazione_client_parser():
    """fetch_raw + parse_hellobus insieme: verifica l'integrazione end-to-end."""
    from quantomanca_bo_bot.parser import parse_hellobus

    async with _client(XML_LIVE) as c:
        raw = await fetch_raw("4022", "27", c)

    passaggi = parse_hellobus(raw)
    assert len(passaggi) == 2
    assert passaggi[1].stato is Stato.DA_SATELLITE
    assert passaggi[1].bus_id == "6914"