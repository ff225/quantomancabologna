"""Handler e wiring dell'Application PTB.

Struttura callback_data (max 64 byte Telegram):
    q:{fermata}:{linea}   — interroga una fermata (da preferiti)
    rm:{id}               — rimuove un preferito
    lang:{codice}         — imposta la lingua
    forget:yes / :no      — conferma/annulla /dimenticami
"""
from __future__ import annotations

import logging
import re
from datetime import time as dtime

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from .client import HelloBusError, query_hellobus
from .config import BOT_TOKEN, DB_PATH
from .db import (
    add_preferito,
    delete_utente,
    get_lang,
    get_preferiti,
    init_db,
    remove_preferito,
    set_lang,
    upsert_utente,
)
from .i18n import lang_from_code, t
from .models import Passaggio, Stato

logger = logging.getLogger(__name__)

# "4022" oppure "4022 27" oppure "4022 81/91"
_INPUT_RE = re.compile(r"^(\d+)\s*(\S*)$")

_STATO_KEY = {
    Stato.DA_SATELLITE: "riga_satellite",
    Stato.PREVISTO:     "riga_previsto",
    Stato.PROGRAMMATO:  "riga_programmato",
    Stato.SCONOSCIUTO:  "riga_sconosciuto",
}

# ---------------------------------------------------------------------------
# Formattazione
# ---------------------------------------------------------------------------

def _fmt_time(orario: dtime | None) -> str:
    return orario.strftime("%H:%M") if orario else "?"


def _fmt_passaggi(
    passaggi: list[Passaggio], fermata: str, linea: str, lang: str
) -> str:
    if not passaggi:
        return t("nessun_passaggio", lang)

    righe = []
    for p in passaggi:
        key = _STATO_KEY[p.stato]
        if p.stato is Stato.SCONOSCIUTO:
            righe.append(t(key, lang, raw=p.raw))
        else:
            extra = " 🦽" if p.pedana else ""
            righe.append(
                t(key, lang, linea=p.linea, orario=_fmt_time(p.orario), extra=extra)
            )

    linea_info = t("linea_info", lang, linea=linea) if linea else ""
    intestazione = t(
        "risultato_header",
        lang,
        fermata=fermata,
        linea_info=linea_info,
        righe="\n".join(righe),
    )
    return intestazione + t("legenda", lang)


def _label_preferito(fermata: str, linea: str, etichetta: str | None) -> str:
    if etichetta:
        return etichetta
    return f"{fermata} · {linea}" if linea else fermata


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

async def _lang(update: Update) -> str:
    """Lingua dell'utente dal DB; default 'it' per chi non ha ancora fatto /start."""
    return await get_lang(update.effective_user.id)


async def _send_result(
    update: Update, fermata: str, linea: str, lang: str
) -> None:
    """Interroga HelloBus e risponde, sia da messaggio libero sia da callback."""
    try:
        passaggi = await query_hellobus(fermata, linea)
    except HelloBusError as exc:
        logger.warning("HelloBusError: %s", exc)
        testo = t("errore_rete", lang)
    else:
        testo = _fmt_passaggi(passaggi, fermata, linea, lang)

    if update.callback_query:
        await update.callback_query.edit_message_text(testo, parse_mode=ParseMode.HTML)
    else:
        await update.message.reply_text(testo, parse_mode=ParseMode.HTML)


# ---------------------------------------------------------------------------
# Handler comandi
# ---------------------------------------------------------------------------

async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = update.effective_user
    # Al primo /start usiamo il language_code di Telegram per impostare la lingua
    lang = lang_from_code(user.language_code)
    await upsert_utente(user.id, lang)
    await update.message.reply_text(t("start", lang), parse_mode=ParseMode.HTML)


async def cmd_preferiti(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_user.id
    lang = await _lang(update)
    preferiti = await get_preferiti(chat_id)

    if not preferiti:
        await update.message.reply_text(
            t("preferiti_vuoti", lang), parse_mode=ParseMode.HTML
        )
        return

    keyboard = [
        [
            InlineKeyboardButton(
                _label_preferito(p.fermata, p.linea, p.etichetta),
                callback_data=f"q:{p.fermata}:{p.linea}",
            ),
            InlineKeyboardButton("🗑", callback_data=f"rm:{p.id}"),
        ]
        for p in preferiti
    ]
    await update.message.reply_text(
        t("preferiti_lista_header", lang),
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cmd_lang(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = await _lang(update)
    keyboard = [[
        InlineKeyboardButton("🇮🇹 Italiano", callback_data="lang:it"),
        InlineKeyboardButton("🇬🇧 English",  callback_data="lang:en"),
    ]]
    await update.message.reply_text(
        t("lang_corrente", lang),
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


async def cmd_dimenticami(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    lang = await _lang(update)
    keyboard = [[
        InlineKeyboardButton("✅ Sì / Yes", callback_data="forget:yes"),
        InlineKeyboardButton("❌ No",        callback_data="forget:no"),
    ]]
    await update.message.reply_text(
        t("dimenticami_conferma", lang),
        parse_mode=ParseMode.HTML,
        reply_markup=InlineKeyboardMarkup(keyboard),
    )


# ---------------------------------------------------------------------------
# Handler messaggi liberi
# ---------------------------------------------------------------------------

async def cmd_salva(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """/salva 4022  oppure  /salva 4022 27 — aggiunge una fermata ai preferiti."""
    lang = await _lang(update)
    args = " ".join(context.args or []).strip()
    m = _INPUT_RE.match(args)
    if not m:
        await update.message.reply_text(
            t("errore_salva_uso", lang), parse_mode=ParseMode.HTML
        )
        return

    fermata, linea = m.group(1), m.group(2)
    chat_id = update.effective_user.id
    linea_info = t("linea_info", lang, linea=linea) if linea else ""

    aggiunto = await add_preferito(chat_id, fermata, linea)
    chiave = "preferito_aggiunto" if aggiunto else "preferito_gia_presente"
    await update.message.reply_text(
        t(chiave, lang, fermata=fermata, linea_info=linea_info),
        parse_mode=ParseMode.HTML,
    )


async def msg_fermata(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """'4022' oppure '4022 27' — interroga la fermata."""
    testo = update.message.text.strip()
    m = _INPUT_RE.match(testo)
    if not m:
        lang = await _lang(update)
        await update.message.reply_text(
            t("errore_input", lang), parse_mode=ParseMode.HTML
        )
        return

    fermata, linea = m.group(1), m.group(2)
    lang = await _lang(update)
    await _send_result(update, fermata, linea, lang)


# ---------------------------------------------------------------------------
# Dispatcher callback inline
# ---------------------------------------------------------------------------

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    await query.answer()   # chiude lo spinner sul bottone

    data = query.data or ""
    chat_id = update.effective_user.id
    lang = await _lang(update)

    if data.startswith("q:"):
        # q:{fermata}:{linea}  — linea può essere ""
        _, fermata, linea = data.split(":", 2)
        await _send_result(update, fermata, linea, lang)

    elif data.startswith("rm:"):
        pid = int(data.split(":", 1)[1])
        rimosso = await remove_preferito(chat_id, pid)
        chiave = "preferito_rimosso" if rimosso else "preferito_non_trovato"
        await query.edit_message_text(t(chiave, lang), parse_mode=ParseMode.HTML)

    elif data.startswith("lang:"):
        new_lang = data.split(":", 1)[1]
        await set_lang(chat_id, new_lang)
        await query.edit_message_text(
            t("lang_impostata", new_lang), parse_mode=ParseMode.HTML
        )

    elif data == "forget:yes":
        await delete_utente(chat_id)
        await query.edit_message_text(
            t("dimenticami_ok", lang), parse_mode=ParseMode.HTML
        )

    elif data == "forget:no":
        await query.edit_message_text(
            t("dimenticami_annullato", lang), parse_mode=ParseMode.HTML
        )


# ---------------------------------------------------------------------------
# Post-init hook: DB pronto prima che il bot accetti messaggi
# ---------------------------------------------------------------------------

async def _post_init(application: Application) -> None:
    await init_db(DB_PATH)
    logger.info("DB inizializzato: %s", DB_PATH)


# ---------------------------------------------------------------------------
# Wiring
# ---------------------------------------------------------------------------

def build_app() -> Application:
    logging.basicConfig(
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        level=logging.INFO,
    )

    app = (
        Application.builder()
        .token(BOT_TOKEN)
        .post_init(_post_init)
        .build()
    )

    app.add_handler(CommandHandler("start",       cmd_start))
    app.add_handler(CommandHandler("salva",       cmd_salva))
    app.add_handler(CommandHandler("preferiti",   cmd_preferiti))
    app.add_handler(CommandHandler("lang",        cmd_lang))
    app.add_handler(CommandHandler("dimenticami", cmd_dimenticami))
    app.add_handler(CallbackQueryHandler(callback_handler))
    # I messaggi liberi vanno per ultimi: filtro testo non-comando
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, msg_fermata))

    return app