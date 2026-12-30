"""База данных бота (SQLite, один файл). Ключей и паролей здесь нет."""
import json
import sqlite3
import threading
import time
from contextlib import contextmanager

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chats (
  chat_id INTEGER PRIMARY KEY, lang TEXT NOT NULL,
  rewards INTEGER NOT NULL DEFAULT 0, tokens INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS watches (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id INTEGER NOT NULL REFERENCES chats(chat_id) ON DELETE CASCADE,
  account TEXT NOT NULL, address TEXT NOT NULL, label TEXT NOT NULL,
  start_id INTEGER NOT NULL, asset_start_id INTEGER NOT NULL,
  reward_sum TEXT NOT NULL DEFAULT '0', reward_count INTEGER NOT NULL DEFAULT 0,
  reward_since REAL,
  UNIQUE (chat_id, account)
);
CREATE INDEX IF NOT EXISTS watches_account ON watches(account);
CREATE TABLE IF NOT EXISTS asset_cursors (
  account TEXT PRIMARY KEY, cursor INTEGER NOT NULL, checked REAL NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS pending_tokens (asset_id INTEGER PRIMARY KEY, seen REAL NOT NULL);
CREATE TABLE IF NOT EXISTS outbox (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  chat_id INTEGER NOT NULL REFERENCES chats(chat_id) ON DELETE CASCADE,
  text TEXT NOT NULL, not_before REAL NOT NULL DEFAULT 0
);
"""


class Storage:
    def __init__(self, path):
        self._lock = threading.RLock()
        self._depth = 0
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript(SCHEMA)
        self._add_column("chats", "renaming", "INTEGER")
        self._add_column("outbox", "keyboard", "TEXT")
        self._add_column("chats", "min_in", "INTEGER NOT NULL DEFAULT 0")   # порог поступлений
        self._add_column("chats", "big", "INTEGER NOT NULL DEFAULT 0")      # крупные переводы сети, 0 – выключено
        self._add_column("chats", "net", "INTEGER NOT NULL DEFAULT 0")      # сбои сети
        self._add_column("chats", "topic", "INTEGER")                       # тема в группе с темами

    def _add_column(self, table, column, kind):
        """Обновляет базу, созданную прошлой версией бота."""
        if column not in [row["name"] for row in self.db.execute(f"PRAGMA table_info({table})")]:
            self.db.execute(f"ALTER TABLE {table} ADD COLUMN {column} {kind}")

    @contextmanager
    def transaction(self):
        """Всё внутри сохраняется целиком или не сохраняется вовсе."""
        with self._lock:
            outer = self._depth == 0
            if outer:
                self.db.execute("BEGIN IMMEDIATE")
            self._depth += 1
            try:
                yield
            except BaseException:
                self._depth -= 1
                if outer:
                    self.db.execute("ROLLBACK")
                raise
            self._depth -= 1
            if outer:
                self.db.execute("COMMIT")

    def all(self, sql, *args):
        with self._lock:
            return self.db.execute(sql, args).fetchall()

    def one(self, sql, *args):
        with self._lock:
            return self.db.execute(sql, args).fetchone()

    def run(self, sql, *args):
        with self.transaction():
            return self.db.execute(sql, args).rowcount

    def get(self, key):
        row = self.one("SELECT value FROM meta WHERE key = ?", key)
        return int(row["value"]) if row else None

    def set(self, key, value):
        self.run("INSERT INTO meta VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value", key, str(value))

    def chat(self, chat_id, lang="ru"):
        self.run("INSERT OR IGNORE INTO chats(chat_id, lang) VALUES (?, ?)", chat_id, lang)
        return self.one("SELECT * FROM chats WHERE chat_id = ?", chat_id)

    def move_chat(self, old, new):
        """Группа стала супергруппой: Telegram дал ей новый номер."""
        with self.transaction():
            if self.one("SELECT 1 FROM chats WHERE chat_id = ?", old):
                self.run("INSERT OR IGNORE INTO chats(chat_id, lang, tokens, big, net) "
                         "SELECT ?, lang, tokens, big, net FROM chats WHERE chat_id = ?", new, old)
                self.run("UPDATE outbox SET chat_id = ? WHERE chat_id = ?", new, old)
                self.run("DELETE FROM chats WHERE chat_id = ?", old)

    def forget_chat(self, chat_id):
        with self.transaction():
            self.run("DELETE FROM chats WHERE chat_id = ?", chat_id)
            self.drop_unused()

    def drop_unused(self):
        self.run("DELETE FROM asset_cursors WHERE account NOT IN (SELECT account FROM watches)")

    def add_watch(self, chat_id, account, address, label, start_id, asset_start_id):
        with self.transaction():
            self.run(
                "INSERT INTO watches(chat_id, account, address, label, start_id, asset_start_id) VALUES (?,?,?,?,?,?)",
                chat_id, account, address, label, start_id, asset_start_id)
            self.run("INSERT OR IGNORE INTO asset_cursors(account, cursor) VALUES (?, ?)", account, asset_start_id)

    def watches(self, chat_id):
        return self.all("SELECT * FROM watches WHERE chat_id = ? ORDER BY id", chat_id)

    def watchers(self, accounts):
        accounts = [a for a in accounts if a]
        marks = ",".join("?" * len(accounts))
        return self.all(
            f"SELECT w.*, c.lang, c.rewards, c.min_in FROM watches w JOIN chats c USING (chat_id) WHERE account IN ({marks})",
            *accounts) if accounts else []

    def queue(self, chat_id, text, keyboard=None):
        self.run("INSERT INTO outbox(chat_id, text, keyboard) VALUES (?, ?, ?)",
                 chat_id, text, json.dumps(keyboard) if keyboard else None)

    def next_message(self):
        return self.one("SELECT o.*, c.topic FROM outbox o JOIN chats c USING (chat_id) WHERE not_before <= ? ORDER BY o.id LIMIT 1", time.time())
