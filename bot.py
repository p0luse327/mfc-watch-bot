"""Telegram-бот: следит за кошельками MFCoin 2.0 и присылает уведомления.

Запуск:    python bot.py
Проверка:  python bot.py --check
"""
import json
import logging
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dialog import Dialog
from mfc import Explorer, ExplorerError
from storage import Storage
from telegram import Telegram, TelegramError
from texts import LANGS
from watcher import Notices, Watcher

log = logging.getLogger("bot")
HERE = Path(__file__).resolve().parent
CONFIG = """# Никому не показывайте этот файл: с токеном ботом может управлять кто угодно.
# POLL_SECONDS: как часто проверять сеть, в секундах (не меньше 5)
POLL_SECONDS=10
"""


# ---------------------------------------------------------------- Фоновые задачи

def deliver_one(storage, telegram):
    """Отправляет одно сообщение из очереди. False – очередь пуста."""
    message = storage.next_message()
    if not message:
        return False
    try:
        telegram.send(message["chat_id"], message["text"],
                      json.loads(message["keyboard"]) if message["keyboard"] else None, message["topic"])
    except TelegramError as error:
        if error.new_chat_id:
            storage.move_chat(message["chat_id"], error.new_chat_id)
        elif "thread not found" in error.description:  # тему в группе удалили
            storage.run("UPDATE chats SET topic = NULL WHERE chat_id = ?", message["chat_id"])
        elif error.code == 403 or "chat not found" in error.description:
            storage.forget_chat(message["chat_id"])  # пользователь заблокировал бота
        elif error.code == 400:
            log.error("Telegram не принял сообщение: %s", error.description)
            storage.run("DELETE FROM outbox WHERE id = ?", message["id"])
        else:
            pause = time.time() + (error.retry_after or 5)
            storage.run("UPDATE outbox SET not_before = ? WHERE chat_id = ?", pause, message["chat_id"])
        return True
    storage.run("DELETE FROM outbox WHERE id = ?", message["id"])
    return True


def forever(step, pause):
    while True:
        try:
            step()
        except Exception:
            log.exception("Сбой, продолжаю работу")
        time.sleep(pause)


def bot_name(telegram):
    """Имя бота нужно для кнопки «Добавить в группу». Без связи с Telegram ждём."""
    while True:
        try:
            return telegram.call("getMe")["username"]
        except TelegramError as error:
            if error.code in (401, 404):
                sys.exit("Telegram не принял токен. Проверьте BOT_TOKEN в config.txt")
            log.warning("Telegram: %s", error)
            time.sleep(error.retry_after or 5)


class Lanes:
    """Восемь очередей: в одном чате ответы идут по порядку, а разные чаты друг друга не ждут."""

    def __init__(self, dialog):
        self.dialog = dialog
        self.lanes = [ThreadPoolExecutor(1) for _ in range(8)]

    def put(self, update):
        source = update.get("message") or update.get("my_chat_member") or update.get("callback_query", {}).get("message") or {}
        self.lanes[source.get("chat", {}).get("id", 0) % len(self.lanes)].submit(self._work, update)

    def _work(self, update):
        try:
            self.dialog.handle(update)
        except TelegramError as error:
            log.warning("Ответ не отправлен: %s", error)
        except Exception:
            log.exception("Не смог обработать сообщение")


def poll_updates(storage, telegram, lanes):
    params = {"timeout": 20, "allowed_updates": ["message", "callback_query", "my_chat_member"]}
    if (offset := storage.get("offset")) is not None:
        params["offset"] = offset
    try:
        updates = telegram.call("getUpdates", http_timeout=25, **params)
    except TelegramError as error:
        log.warning("Telegram: %s", error)
        if error.code == 409:
            log.warning("Бот уже запущен в другом месте. Оставьте одну копию.")
        time.sleep(error.retry_after or (1 if error.code == 0 else 5))
        return
    for update in updates:
        lanes.put(update)
        storage.set("offset", update["update_id"] + 1)


def load_env(path):
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            key, separator, value = line.partition("=")
            if separator and not key.strip().startswith("#"):
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


TOKEN_FORMAT = re.compile(r"\d+:[\w-]{30,}")


def ask_token(path):
    """Первый запуск: спрашивает токен и сохраняет его в config.txt."""
    print("Первый запуск. Скопируйте токен из чата с @BotFather, вставьте сюда и нажмите Enter.")
    token = input("Токен: ").strip()
    if TOKEN_FORMAT.fullmatch(token):
        lines = (path.read_text(encoding="utf-8-sig") if path.exists() else CONFIG).splitlines()
        lines = [line for line in lines if not line.startswith("BOT_TOKEN=")]
        path.write_text("\n".join([*lines, f"BOT_TOKEN={token}", ""]), encoding="utf-8")
        print("Токен сохранён в config.txt. Никому не показывайте этот файл.")
    return token


def introduce(storage, telegram):
    """Заполняет в Telegram меню команд, описание и аватарку бота."""
    try:
        for lang, texts in LANGS.items():
            code = "" if lang == "en" else lang  # английский показывается всем, для кого нет своего языка
            telegram.call("setMyCommands", language_code=code, commands=[
                {"command": name, "description": texts[f"c_{name}"]} for name in ("menu", "add", "list", "settings", "help")])
            telegram.call("setMyCommands", language_code=code, scope={"type": "all_group_chats"}, commands=[
                {"command": name, "description": texts[f"c_{name}"]} for name in ("network", "settings")])
            telegram.call("setMyDescription", language_code=code, description=texts["about"])
            telegram.call("setMyShortDescription", language_code=code, short_description=texts["about_short"])
        if not storage.get("avatar_set"):  # один раз, чтобы не затереть вашу картинку потом
            telegram.set_photo((HERE / "avatar.jpg").read_bytes())
            storage.set("avatar_set", 1)
    except (TelegramError, OSError) as error:
        log.warning("Профиль бота обновлён не полностью: %s", error)


def check(telegram, explorer):
    ok = True
    for name, probe in (
        ("Telegram", lambda: "бот @" + telegram.call("getMe")["username"]),
        ("MFCoin, состояние", lambda: f"блок {explorer.status()[1]}"),
        ("MFCoin, события", lambda: f"последнее событие №{explorer.newest_event_id()}"),
        ("MFCoin, токены", lambda: f"токенов на странице: {len(explorer.newest_tokens())}"),
    ):
        try:
            print(f"[OK]     {name}: {probe()}")
        except (TelegramError, ExplorerError, KeyError) as error:
            ok = False
            print(f"[ОШИБКА] {name}: {error}")
    return ok


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    load_env(HERE / "config.txt")
    token = os.environ.get("BOT_TOKEN", "")
    if not token and sys.stdin and sys.stdin.isatty():
        token = ask_token(HERE / "config.txt")
    if not TOKEN_FORMAT.fullmatch(token):
        sys.exit("Токен пустой или скопирован не полностью. Он должен стоять в config.txt после BOT_TOKEN=")
    telegram = Telegram(token, os.environ.get("TELEGRAM_API", "https://api.telegram.org"))
    explorer = Explorer(os.environ.get("MFC_API", "https://mf.life/api/mainnet-explorer"))
    if "--check" in sys.argv:
        sys.exit(0 if check(telegram, explorer) else 1)

    storage = Storage(os.environ.get("DB_PATH", str(HERE / "bot.db")))
    web = os.environ.get("MFC_WEB", "https://mf.life/mainnet-explorer")
    watcher = Watcher(storage, explorer, Notices(web))

    def deliver():
        while deliver_one(storage, telegram):
            time.sleep(0.05)

    check(telegram, explorer)
    lanes = Lanes(Dialog(storage, explorer, telegram, web, bot_name(telegram)))
    threading.Thread(target=introduce, args=(storage, telegram), daemon=True).start()
    interval = max(5, int(os.environ.get("POLL_SECONDS", "10")))
    threading.Thread(target=forever, args=(watcher.round, interval), daemon=True).start()
    threading.Thread(target=forever, args=(deliver, 0.5), daemon=True).start()
    log.info("Бот работает. Остановить: Ctrl+C")
    try:
        forever(lambda: poll_updates(storage, telegram, lanes), 0)
    except KeyboardInterrupt:
        log.info("Остановлен")


if __name__ == "__main__":
    main()
