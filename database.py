#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ==============================================================================
# PROJEKT      : COMTUX (Communication with TUX) — Befehlsverlauf
# DATEI        : database.py
# AUTOR        : Heiko Schaefer (TUXPLAYER) — tuxhs.de
# VERSION      : 2.0.3
# DATUM        : 12.11.2026
# UHRZEIT      : 02:43:15
# LIZENZ       : GPL-3.0-or-later — (c) 2026 Heiko Schaefer (TUXPLAYER)
#
# ZWECK        : Lokale SQLite-Datenbank fuer den COMTUX-Befehlsverlauf.
#                Haelt fest, welcher erkannte Text wann zu welcher Aktion
#                gefuehrt hat — Grundlage fuer Nachvollziehbarkeit und
#                spaetere Treffsicherheits-Auswertung.
#
# AENDERUNG    : v2.0.0 — Home-Assistant-Teile vollstaendig entfernt.
#                Die Tabellen ha_config und entity_mapping sowie alle
#                zugehoerigen Methoden sind weggefallen; uebrig bleibt
#                ausschliesslich befehlsverlauf. Bestehende comtux.db
#                Dateien werden durch migrate() bereinigt.
#
# DATENSCHUTZ  : Rein lokal. Kein Netzwerkzugriff, keine Uebertragung.
#                Siehe PRIVACY.md.
# TUXPLAYER-RHODIUM-STANDARD
# ==============================================================================

import os
import sqlite3
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH    = os.path.join(SCRIPT_DIR, "comtux.db")

# Tabellen, die es in COMTUX bis v3.2.0 gab und die mit der
# Home-Assistant-Entfernung ersatzlos entfallen.
_OBSOLETE_TABLES = ("ha_config", "entity_mapping")


class ComtuxDB:
    """Lokale SQLite-Datenbank fuer den COMTUX-Befehlsverlauf."""

    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        self._init_db()
        self.migrate()

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self):
        """Legt die Verlaufstabelle an, falls sie noch nicht existiert."""
        with self._connect() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS befehlsverlauf (
                    id      INTEGER PRIMARY KEY AUTOINCREMENT,
                    zeit    TEXT    NOT NULL,
                    befehl  TEXT    NOT NULL,
                    aktion  TEXT,
                    erfolg  INTEGER NOT NULL DEFAULT 1
                );

                CREATE INDEX IF NOT EXISTS idx_verlauf_zeit
                    ON befehlsverlauf (zeit);
            """)

    def migrate(self):
        """Entfernt die Home-Assistant-Tabellen aus einer Altbestands-DB.

        Gibt die Namen der tatsaechlich entfernten Tabellen zurueck, damit
        der Aufrufer das protokollieren kann. Laeuft bei jedem Start und
        ist bewusst idempotent.
        """
        removed = []
        with self._connect() as conn:
            for table in _OBSOLETE_TABLES:
                exists = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                    (table,)
                ).fetchone()
                if exists:
                    conn.execute(f"DROP TABLE {table}")
                    removed.append(table)
        return removed

    # ------------------------------------------------------------------
    # Befehlsverlauf
    # ------------------------------------------------------------------

    def verlauf_add(self, befehl: str, aktion: str = "", erfolg: bool = True):
        now = datetime.now().isoformat(timespec="seconds")
        with self._connect() as conn:
            conn.execute(
                "INSERT INTO befehlsverlauf (zeit, befehl, aktion, erfolg) "
                "VALUES (?,?,?,?)",
                (now, befehl, aktion, int(erfolg))
            )

    def verlauf_get(self, limit: int = 50) -> list[dict]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM befehlsverlauf ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
            return [dict(r) for r in rows]

    def verlauf_count(self) -> int:
        with self._connect() as conn:
            return conn.execute(
                "SELECT COUNT(*) FROM befehlsverlauf"
            ).fetchone()[0]

    def verlauf_clear(self):
        with self._connect() as conn:
            conn.execute("DELETE FROM befehlsverlauf")
