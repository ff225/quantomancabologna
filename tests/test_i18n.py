from quantomanca_bo_bot.i18n import t, lang_from_code, LINGUE

# --- lang_from_code ---

def test_codice_semplice():
    assert lang_from_code("it") == "it"
    assert lang_from_code("en") == "en"

def test_codice_con_regione():
    assert lang_from_code("it-IT") == "it"
    assert lang_from_code("en-US") == "en"
    assert lang_from_code("en-GB") == "en"

def test_codice_sconosciuto_fallback():
    assert lang_from_code("fr") == "it"
    assert lang_from_code("zh-CN") == "it"

def test_none_fallback():
    assert lang_from_code(None) == "it"

# --- t() ---

def test_stringa_base():
    assert "4022" in t("errore_input", "it", )
    assert "4022" in t("errore_input", "en")

def test_interpolazione():
    s = t("preferito_aggiunto", "it", fermata="4022", linea_info=" · linea 27")
    assert "4022" in s
    assert "linea 27" in s

def test_fallback_su_it_se_lingua_mancante():
    # Se una stringa esiste solo in 'it', viene restituita anche per 'en'
    # (non capita con le stringhe attuali, ma il meccanismo deve reggere)
    from quantomanca_bo_bot.i18n import _STRINGS
    _STRINGS["__test__"] = {"it": "ciao"}
    assert t("__test__", "en") == "ciao"
    del _STRINGS["__test__"]

def test_chiave_inesistente_restituisce_chiave():
    assert t("chiave_che_non_esiste", "it") == "chiave_che_non_esiste"

def test_tutte_le_chiavi_hanno_entrambe_le_lingue():
    """Verifica che nessuna stringa manchi di una traduzione."""
    from quantomanca_bo_bot.i18n import _STRINGS
    for chiave, blocco in _STRINGS.items():
        for lang in LINGUE:
            assert lang in blocco, (
                f"Chiave '{chiave}' manca della lingua '{lang}'"
            )