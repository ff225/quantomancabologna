"""Internazionalizzazione: italiano (default) e inglese.

Uso:
    from .i18n import t, lang_from_code

    lang = lang_from_code(update.effective_user.language_code)
    await update.message.reply_text(t("start", lang))
    await update.message.reply_text(t("preferito_aggiunto", lang, fermata="4022"))
"""
from __future__ import annotations

# ---------------------------------------------------------------------------
# Stringhe
# ---------------------------------------------------------------------------

_STRINGS: dict[str, dict[str, str]] = {
    # /start
    "start": {
        "it": (
            "👋 Ciao! Sono il bot per i bus TPER di Bologna.\n\n"
            "Mandami il codice della fermata (es. <code>4022</code>) "
            "o fermata e linea (es. <code>4022 27</code>) "
            "per vedere i prossimi passaggi.\n\n"
            "<b>Comandi disponibili</b>\n"
            "/salva — aggiungi una fermata ai preferiti\n"
            "/preferiti — le tue fermate salvate\n"
            "/lang — cambia lingua (italiano/english)\n"
            "/dimenticami — cancella tutti i tuoi dati"
        ),
        "en": (
            "👋 Hi! I'm the TPER Bologna bus bot.\n\n"
            "Send me a stop code (e.g. <code>4022</code>) "
            "or stop and line (e.g. <code>4022 27</code>) "
            "to see the next arrivals.\n\n"
            "<b>Available commands</b>\n"
            "/salva — add a stop to your favourites\n"
            "/preferiti — your saved stops\n"
            "/lang — change language (italiano/english)\n"
            "/dimenticami — delete all your data"
        ),
    },

    # Formato risposta passaggi
    # {fermata}, {linea} ("tutte le linee" se ""), {righe} = righe già formattate
    "risultato_header": {
        "it": "🚏 <b>Fermata {fermata}</b>{linea_info}\n\n{righe}",
        "en": "🚏 <b>Stop {fermata}</b>{linea_info}\n\n{righe}",
    },
    "linea_info": {
        "it": " · linea {linea}",
        "en": " · line {linea}",
    },
    # Riga singola per un Passaggio DaSatellite o Previsto
    # {linea}, {orario}, {extra} = " 🦽" se pedana, "" altrimenti
    "riga_satellite": {
        "it": "📡 <b>{linea}</b>  {orario}{extra}",
        "en": "📡 <b>{linea}</b>  {orario}{extra}",
    },
    "riga_previsto": {
        "it": "🕐 <b>{linea}</b>  {orario}{extra}",
        "en": "🕐 <b>{linea}</b>  {orario}{extra}",
    },
    "riga_programmato": {
        "it": "📋 <b>{linea}</b>  {orario}{extra}",
        "en": "📋 <b>{linea}</b>  {orario}{extra}",
    },
    "riga_sconosciuto": {
        "it": "❓ {raw}",
        "en": "❓ {raw}",
    },
    "nessun_passaggio": {
        "it": "Nessun passaggio trovato per questa fermata.",
        "en": "No arrivals found for this stop.",
    },

    # Legenda stati (mostrata in fondo alla risposta)
    "legenda": {
        "it": "\n<i>📡 satellite · 🕐 previsto · 📋 programmato</i>",
        "en": "\n<i>📡 satellite · 🕐 estimated · 📋 scheduled</i>",
    },

    # Errori
    "errore_rete": {
        "it": "⚠️ Non riesco a contattare il servizio TPER. Riprova tra qualche secondo.",
        "en": "⚠️ Can't reach the TPER service. Please try again in a moment.",
    },
    "errore_input": {
        "it": (
            "Non ho capito. Mandami:\n"
            "• il codice fermata: 3-5 cifre (es. <code>4022</code>)\n"
            "• oppure fermata e linea (es. <code>4022 27</code>)"
        ),
        "en": (
            "I didn't understand that. Send me:\n"
            "• a stop code: 3-5 digits (e.g. <code>4022</code>)\n"
            "• or stop and line (e.g. <code>4022 27</code>)"
        ),
    },
    "errore_salva_uso": {
        "it": (
            "Uso: <code>/salva 4022</code> oppure <code>/salva 4022 27</code>\n"
            "Il codice fermata deve essere di 3-5 cifre."
        ),
        "en": (
            "Usage: <code>/salva 4022</code> or <code>/salva 4022 27</code>\n"
            "The stop code must be 3-5 digits."
        ),
    },

    # Preferiti
    "preferito_aggiunto": {
        "it": "✅ Fermata <code>{fermata}</code>{linea_info} aggiunta ai preferiti.",
        "en": "✅ Stop <code>{fermata}</code>{linea_info} added to favourites.",
    },
    "preferito_gia_presente": {
        "it": "La fermata <code>{fermata}</code>{linea_info} è già nei tuoi preferiti.",
        "en": "Stop <code>{fermata}</code>{linea_info} is already in your favourites.",
    },
    "preferiti_lista_header": {
        "it": "⭐ <b>I tuoi preferiti</b>\nTocca una fermata per interrogarla:",
        "en": "⭐ <b>Your favourites</b>\nTap a stop to query it:",
    },
    "preferiti_vuoti": {
        "it": (
            "Non hai ancora nessun preferito.\n"
            "Usa /salva per aggiungerne (es. <code>/salva 4022</code>)."
        ),
        "en": (
            "You have no favourites yet.\n"
            "Use /salva to add one (e.g. <code>/salva 4022</code>)."
        ),
    },
    "preferiti_limite": {
        "it": "⚠️ Hai raggiunto il limite di {max} preferiti. Rimuovine uno prima di aggiungerne altri.",
        "en": "⚠️ You've reached the limit of {max} favourites. Remove one before adding more.",
    },
    "preferito_rimosso": {
        "it": "🗑 Fermata rimossa dai preferiti.",
        "en": "🗑 Stop removed from favourites.",
    },
    "preferito_non_trovato": {
        "it": "Non ho trovato quel preferito. Forse era già stato rimosso.",
        "en": "That favourite wasn't found. It may have already been removed.",
    },

    # /dimenticami
    "dimenticami_conferma": {
        "it": (
            "⚠️ Stai per cancellare tutti i tuoi dati (preferiti e impostazioni).\n"
            "Sei sicuro?"
        ),
        "en": (
            "⚠️ You're about to delete all your data (favourites and settings).\n"
            "Are you sure?"
        ),
    },
    "dimenticami_ok": {
        "it": "✅ Fatto. Tutti i tuoi dati sono stati cancellati.",
        "en": "✅ Done. All your data has been deleted.",
    },
    "dimenticami_annullato": {
        "it": "Operazione annullata.",
        "en": "Operation cancelled.",
    },

    # /lang
    "lang_corrente": {
        "it": "🌐 Lingua attuale: <b>Italiano</b>. Scegli:",
        "en": "🌐 Current language: <b>English</b>. Choose:",
    },
    "lang_impostata": {
        "it": "🌐 Lingua impostata: <b>Italiano</b>.",
        "en": "🌐 Language set: <b>English</b>.",
    },
}

# ---------------------------------------------------------------------------
# Lingue supportate
# ---------------------------------------------------------------------------

LINGUE: frozenset[str] = frozenset({"it", "en"})
DEFAULT_LANG = "it"

# Prefissi Telegram → codice lingua del bot.
# "it-IT", "it-CH" → "it"; "en-US", "en-GB" → "en".
_PREFISSO: dict[str, str] = {"it": "it", "en": "en"}


def lang_from_code(language_code: str | None) -> str:
    """Normalizza il language_code di Telegram in 'it' o 'en'.

    Telegram può restituire 'it', 'it-IT', 'en-US', None, ecc.
    """
    if not language_code:
        return DEFAULT_LANG
    prefix = language_code.split("-")[0].lower()
    return _PREFISSO.get(prefix, DEFAULT_LANG)


def t(chiave: str, lang: str, **kwargs: str) -> str:
    """Recupera la stringa per chiave e lingua, con interpolazione opzionale.

    Se la chiave non esiste cade su 'it'; se non esiste nemmeno in 'it'
    restituisce la chiave stessa (fail silenzioso, visibile subito in test).
    """
    blocco = _STRINGS.get(chiave, {})
    template = blocco.get(lang) or blocco.get(DEFAULT_LANG) or chiave
    return template.format_map(kwargs) if kwargs else template