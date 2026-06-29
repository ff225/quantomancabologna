from datetime import time

from quantomanca_bo_bot.models import Stato
from quantomanca_bo_bot.parser import parse_hellobus

# --- Campioni REALI catturati da te ---
XML_CON_ORA = (
    '<string xmlns="https://hellobuswsweb.tper.it/web-services/hellobus.asmx">'
    'TperHellobus: (x11:23) 27A Previsto 11:24 (Bus5556 CON PEDANA), '
    '27B Previsto 11:32 (Bus6554 CON PEDANA)</string>'
)
XML_LIVE = (
    '<string xmlns="https://hellobuswsweb.tper.it/web-services/hellobus.asmx">'
    'TperHellobus: 27B Previsto 11:47 (Bus6915 CON PEDANA), '
    '27A DaSatellite 11:59 (Bus6914 CON PEDANA)</string>'
)


def test_campione_con_ora_di_riferimento():
    p = parse_hellobus(XML_CON_ORA)
    assert len(p) == 2
    assert p[0].linea == "27A"
    assert p[0].orario == time(11, 24)
    assert p[0].stato is Stato.PREVISTO
    assert p[0].bus_id == "5556"
    assert p[0].pedana is True
    assert p[1].linea == "27B" and p[1].orario == time(11, 32)


def test_campione_live_stati_misti():
    p = parse_hellobus(XML_LIVE)
    assert p[0].stato is Stato.PREVISTO       # 27B
    assert p[1].stato is Stato.DA_SATELLITE    # 27A
    assert p[1].bus_id == "6914"


def test_singolo_passaggio():  # il caso che mandava in errore il bot di cttynul
    p = parse_hellobus("TperHellobus: 27A DaSatellite 11:59 (Bus6914 CON PEDANA)")
    assert len(p) == 1 and p[0].linea == "27A"


def test_linea_con_slash():  # suburbane tipo "81/91": linea NON decomposta
    p = parse_hellobus("TperHellobus: 81/91 DaSatellite 14:03 (Bus7001)")
    assert p[0].linea == "81/91"
    assert p[0].bus_id == "7001" and p[0].pedana is False


def test_linea_lettera():
    p = parse_hellobus("TperHellobus: A Previsto 08:15 (Bus5000 CON PEDANA)")
    assert p[0].linea == "A"


def test_senza_bus_ne_pedana():  # IPOTETICO: da validare su risposta reale
    p = parse_hellobus("TperHellobus: 28 Previsto 09:05")
    assert p[0].linea == "28" and p[0].orario == time(9, 5)
    assert p[0].bus_id is None and p[0].pedana is False


def test_payload_vuoto():
    assert parse_hellobus("") == []


def test_segmento_non_riconosciuto():  # IPOTETICO: formato d'errore TPER ignoto
    p = parse_hellobus("TperHellobus: qualcosa di inatteso")
    assert len(p) == 1 and p[0].stato is Stato.SCONOSCIUTO
    assert p[0].raw == "qualcosa di inatteso"