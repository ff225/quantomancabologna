"""Schema e CRUD per utenti e preferiti.

Pattern: connessione aperta per operazione con aiosqlite.
WAL + foreign keys abilitati all'init; sicuro a questa scala.
Il percorso viene fissato una volta da init_db() e usato da tutte le funzioni.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import aiosqlite

# ---------------------------------------------------------------------------
# Stato del modulo
# ---------------------------------------------------------------------------

_DB_PATH: Path | None = None


def _path() -> Path:
    if _DB_PATH is None:
        raise RuntimeError("DB non inizializzato: chiama prima init_db()")
    return _DB_PATH


# ---------------------------------------------------------------------------
# Modello
# ---------------------------------------------------------------------------

@dataclass
class Preferito:
    id: int
    fermata: str
    linea: str        # "" = tutte le linee di quella fermata
    etichetta: str | None


# ---------------------------------------------------------------------------
# Init
# ---------------------------------------------------------------------------

async def init_db(path: Path | str) -> None:
    """Crea le tabelle se non esistono e abilita WAL + foreign keys."""
    global _DB_PATH
    _DB_PATH = Path(path)

    async with aiosqlite.connect(_DB_PATH) as db:
        await db.execute("PRAGMA journal_mode=WAL")
        await db.execute("PRAGMA foreign_keys=ON")
        await db.execute("""
            CREATE TABLE IF NOT EXISTS utenti (
                chat_id    INTEGER PRIMARY KEY,
                lang       TEXT    NOT NULL DEFAULT 'it',
                created_at TEXT    NOT NULL DEFAULT (datetime('now'))
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS preferiti (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id    INTEGER NOT NULL
                               REFERENCES utenti(chat_id) ON DELETE CASCADE,
                fermata    TEXT    NOT NULL,
                linea      TEXT    NOT NULL DEFAULT '',
                etichetta  TEXT,
                created_at TEXT    NOT NULL DEFAULT (datetime('now')),
                UNIQUE(chat_id, fermata, linea)
            )
        """)
        await db.commit()


# ---------------------------------------------------------------------------
# Utenti
# ---------------------------------------------------------------------------

async def upsert_utente(chat_id: int, lang: str = "it") -> None:
    """Crea l'utente se non esiste; aggiorna la lingua se esiste già."""
    async with aiosqlite.connect(_path()) as db:
        await db.execute("PRAGMA foreign_keys=ON")
        await db.execute(
            """
            INSERT INTO utenti(chat_id, lang) VALUES(?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET lang = excluded.lang
            """,
            (chat_id, lang),
        )
        await db.commit()


async def get_lang(chat_id: int) -> str:
    """Restituisce la lingua dell'utente; 'it' se non ancora registrato."""
    async with aiosqlite.connect(_path()) as db:
        cur = await db.execute(
            "SELECT lang FROM utenti WHERE chat_id = ?", (chat_id,)
        )
        row = await cur.fetchone()
    return row[0] if row else "it"


async def set_lang(chat_id: int, lang: str) -> None:
    """Aggiorna la lingua; crea l'utente se non esiste."""
    await upsert_utente(chat_id, lang)


# ---------------------------------------------------------------------------
# Preferiti
# ---------------------------------------------------------------------------

async def add_preferito(
    chat_id: int,
    fermata: str,
    linea: str = "",
    etichetta: str | None = None,
) -> bool:
    """Aggiunge un preferito. Restituisce False se già presente (UNIQUE), True altrimenti."""
    await upsert_utente(chat_id)   # garantisce che l'utente esista (FK)
    async with aiosqlite.connect(_path()) as db:
        await db.execute("PRAGMA foreign_keys=ON")
        try:
            await db.execute(
                """
                INSERT INTO preferiti(chat_id, fermata, linea, etichetta)
                VALUES(?, ?, ?, ?)
                """,
                (chat_id, fermata, linea, etichetta),
            )
            await db.commit()
            return True
        except aiosqlite.IntegrityError:
            return False


async def get_preferiti(chat_id: int) -> list[Preferito]:
    """Restituisce i preferiti dell'utente, ordinati per data di inserimento."""
    async with aiosqlite.connect(_path()) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            """
            SELECT id, fermata, linea, etichetta
            FROM preferiti
            WHERE chat_id = ?
            ORDER BY created_at
            """,
            (chat_id,),
        )
        rows = await cur.fetchall()
    return [Preferito(r["id"], r["fermata"], r["linea"], r["etichetta"]) for r in rows]


async def remove_preferito(chat_id: int, preferito_id: int) -> bool:
    """Rimuove un preferito per id (solo se appartiene al chat_id).
    Restituisce True se rimosso, False se non trovato."""
    async with aiosqlite.connect(_path()) as db:
        cur = await db.execute(
            "DELETE FROM preferiti WHERE id = ? AND chat_id = ?",
            (preferito_id, chat_id),
        )
        await db.commit()
    return cur.rowcount > 0


async def delete_utente(chat_id: int) -> None:
    """Cancella l'utente e, per CASCADE, tutti i suoi preferiti (GDPR)."""
    async with aiosqlite.connect(_path()) as db:
        await db.execute("PRAGMA foreign_keys=ON")
        await db.execute("DELETE FROM utenti WHERE chat_id = ?", (chat_id,))
        await db.commit()