"""Test del layer DB con database temporaneo su disco (tmp_path)."""
import pytest
from quantomanca_bo_bot.db import (
    init_db,
    upsert_utente,
    get_lang,
    set_lang,
    add_preferito,
    get_preferiti,
    remove_preferito,
    delete_utente,
)


@pytest.fixture(autouse=True)
async def db(tmp_path):
    """Ogni test ha il suo DB fresco su disco."""
    await init_db(tmp_path / "test.db")


# --- Utenti ---

async def test_utente_default_lang():
    assert await get_lang(999) == "it"   # utente inesistente → default


async def test_upsert_crea_e_aggiorna():
    await upsert_utente(1, "it")
    assert await get_lang(1) == "it"
    await upsert_utente(1, "en")         # aggiorna
    assert await get_lang(1) == "en"


async def test_set_lang():
    await set_lang(2, "en")
    assert await get_lang(2) == "en"


# --- Preferiti ---

async def test_add_e_get_preferiti():
    assert await add_preferito(1, "4022", "27") is True
    pref = await get_preferiti(1)
    assert len(pref) == 1
    assert pref[0].fermata == "4022"
    assert pref[0].linea == "27"


async def test_add_duplicato_restituisce_false():
    await add_preferito(1, "4022", "27")
    assert await add_preferito(1, "4022", "27") is False
    assert len(await get_preferiti(1)) == 1   # ancora uno solo


async def test_add_stessa_fermata_linea_diversa():
    await add_preferito(1, "4022", "27")
    assert await add_preferito(1, "4022", "14") is True
    assert len(await get_preferiti(1)) == 2


async def test_add_senza_linea():
    """Fermata senza linea = tutte le linee."""
    assert await add_preferito(1, "4022") is True
    pref = await get_preferiti(1)
    assert pref[0].linea == ""


async def test_etichetta():
    await add_preferito(1, "4022", "27", etichetta="Casa")
    pref = await get_preferiti(1)
    assert pref[0].etichetta == "Casa"


async def test_remove_preferito():
    await add_preferito(1, "4022", "27")
    pref = await get_preferiti(1)
    rimosso = await remove_preferito(1, pref[0].id)
    assert rimosso is True
    assert await get_preferiti(1) == []


async def test_remove_preferito_altro_utente():
    """Un utente non può rimuovere i preferiti di un altro."""
    await add_preferito(1, "4022", "27")
    pref = await get_preferiti(1)
    assert await remove_preferito(2, pref[0].id) is False


async def test_remove_inesistente_restituisce_false():
    assert await remove_preferito(1, 9999) is False


# --- GDPR ---

async def test_delete_utente_rimuove_preferiti():
    """CASCADE: cancellando l'utente spariscono anche i suoi preferiti."""
    await add_preferito(1, "4022", "27")
    await delete_utente(1)
    # L'utente non esiste più: get_lang torna al default
    assert await get_lang(1) == "it"
    # I preferiti sono stati cancellati in cascade
    assert await get_preferiti(1) == []