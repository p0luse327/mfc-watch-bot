"""Экраны бота и ответы на сообщения."""
import html
import logging
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from card import receive_card
from mfc import MFC_DECIMALS, AddressError, ExplorerError, clean_name, decode_address, event_time, format_units
from telegram import TelegramError, button, copy, inline, link
from texts import LANGS, guess_language, t
from watcher import LAG_BLOCKS, token_unit

log = logging.getLogger("bot")
MAX_WALLETS = 10
NAME_LENGTH = 24
RECENT = 5
MFC = 10 ** MFC_DECIMALS
MIN_CHOICES = (0, MFC // 100, MFC // 10, MFC, 10 * MFC, 100 * MFC)
BIG_CHOICES = (10 * MFC, 100 * MFC, 1000 * MFC, 10_000 * MFC)
BIG_DEFAULT = 100 * MFC
MENU_BUTTON = "🏠 MFC Watch"  # одна и та же на всех языках
MENU = {"keyboard": [[{"text": MENU_BUTTON}]], "resize_keyboard": True, "is_persistent": True}
ADDRESS = re.compile(r"\bt?mfcx1[0-9a-zA-Z]+")
PRIVATE_KEY = re.compile(r"\b(?:0x)?[0-9a-fA-F]{64}\b")


def looks_secret(text):
    words = text.lower().split()
    seed = len(words) in (12, 15, 18, 21, 24) and all(re.fullmatch(r"[a-z]{3,8}", w) for w in words)
    return seed or bool(PRIVATE_KEY.search(text))


class Dialog:
    def __init__(self, storage, explorer, telegram, web, username, clock=time.time):
        self.username = username
        self.reports = threading.Semaphore(1)  # отчёты по одному, чтобы не занимать весь лимит запросов
        self._admins = {}
        self.db, self.api, self.tg, self.web, self.clock = storage, explorer, telegram, web.rstrip("/"), clock
        self.pool = ThreadPoolExecutor(MAX_WALLETS)

    # ------------------------------------------------ входящие сообщения и нажатия

    def handle(self, update):
        if "my_chat_member" in update:
            self._membership(update["my_chat_member"])
        elif "callback_query" in update:
            query = update["callback_query"]
            message = query.get("message")
            if message and message["chat"]["type"] == "private":
                self._press(query)
            elif message and message["chat"]["type"] in ("group", "supergroup"):
                self._group_press(query)
        elif "message" in update:
            kind = update["message"]["chat"]["type"]
            if kind == "private":
                self._message(update["message"])
            elif kind in ("group", "supergroup"):
                self._group_message(update["message"])

    # ------------------------------------------------ группы

    def _membership(self, change):
        """Бота добавили в группу или убрали из неё."""
        chat = change["chat"]
        if chat["type"] not in ("group", "supergroup"):
            return
        inside = lambda member: member["status"] in ("member", "administrator") or bool(member.get("is_member"))
        before, after = inside(change["old_chat_member"]), inside(change["new_chat_member"])
        if before and not after:
            self.db.forget_chat(chat["id"])
        elif after and not before:
            row = self._group(chat["id"], change.get("from", {}))
            self.tg.send(chat["id"], t(row["lang"], "g_hello", amount=format_units(row["big"] or BIG_DEFAULT)),
                         inline(button(t(row["lang"], "b_set"), "set")))

    def _group(self, chat_id, user):
        with self.db.transaction():
            if not self.db.one("SELECT 1 FROM chats WHERE chat_id = ?", chat_id):
                self._chat(chat_id, user)
                # Язык берём тот, который этот человек выбрал в личном чате с ботом.
                own = self.db.one("SELECT lang FROM chats WHERE chat_id = ?", user.get("id"))
                lang = own["lang"] if own else guess_language(user.get("language_code"))
                self.db.run("UPDATE chats SET lang = ?, big = ?, tokens = 1, net = 1 WHERE chat_id = ?", lang, BIG_DEFAULT, chat_id)
            return self.db.chat(chat_id)

    def _is_admin(self, chat_id, user_id):
        at, admins = self._admins.get(chat_id, (0, ()))
        if self.clock() - at > 60:
            admins = {member["user"]["id"] for member in self.tg.call("getChatAdministrators", chat_id=chat_id)}
            self._admins[chat_id] = self.clock(), admins
        return user_id in admins

    def _group_message(self, message):
        """В группе бот отвечает только на две команды. Остальные сообщения не читает."""
        chat_id = message["chat"]["id"]
        if "migrate_to_chat_id" in message:
            self.db.move_chat(chat_id, message["migrate_to_chat_id"])
            return
        command, _, name = (message.get("text") or "").split(" ")[0].partition("@")
        if command not in ("/settings", "/network") or name and name.lower() != self.username.lower():
            return
        user = message.get("from", {})
        chat = self._group(chat_id, user)
        topic = message.get("message_thread_id") if message.get("is_topic_message") else None
        if command == "/network":
            text, _ = self._network(chat)
            self.tg.send(chat_id, text, topic=topic)
            return
        anonymous = message.get("sender_chat", {}).get("id") == chat_id  # администратор пишет от имени группы
        if not anonymous and not self._is_admin(chat_id, user.get("id")):
            self.tg.send(chat_id, t(chat["lang"], "g_admins"), topic=topic)
            return
        self.db.run("UPDATE chats SET topic = ? WHERE chat_id = ?", topic, chat_id)
        self.tg.send(chat_id, *self._group_settings(chat), topic=topic)

    def _group_press(self, query):
        message = query["message"]
        chat_id = message["chat"]["id"]
        chat = self._group(chat_id, query["from"])
        if not self._is_admin(chat_id, query["from"]["id"]):
            self.tg.call("answerCallbackQuery", callback_query_id=query["id"], text=t(chat["lang"], "g_admins"), show_alert=True)
            return
        self._answer(query)
        action, _, value = query.get("data", "").partition(":")
        if action == "tg" and value in ("tokens", "net"):
            self.db.run(f"UPDATE chats SET {value} = 1 - {value} WHERE chat_id = ?", chat_id)
        elif action == "big" and value.isdigit() and int(value) in (0, *BIG_CHOICES):
            self.db.run("UPDATE chats SET big = ? WHERE chat_id = ?", int(value), chat_id)
        elif action == "l" and value in LANGS:
            self.db.run("UPDATE chats SET lang = ? WHERE chat_id = ?", value, chat_id)
        chat = self.db.chat(chat_id)
        if action == "bigs":
            screen = self._amounts(chat, "g_big", "big", chat["big"], (*BIG_CHOICES, 0), "off")
        elif action == "lang":
            screen = self._languages(chat["lang"])
        else:
            screen = self._group_settings(chat)
        self._replace(chat_id, message["message_id"], screen)

    def _group_settings(self, chat):
        lang = chat["lang"]
        big = t(lang, "from_amount", amount=format_units(chat["big"])) if chat["big"] else t(lang, "off")
        return t(lang, "g_settings"), inline(
            button(t(lang, "s_big", value=big), "bigs", "success" if chat["big"] else None),
            self._toggle(chat, "tokens"), self._toggle(chat, "net"),
            button(t(lang, "s_lang", name=LANGS[lang]["name"]), "lang"))

    # ------------------------------------------------ личный чат

    def _chat(self, chat_id, user):
        return self.db.chat(chat_id, guess_language(user.get("language_code")))

    def _message(self, message):
        text = (message.get("text") or "").strip()
        chat = self._chat(message["chat"]["id"], message.get("from", {}))
        chat_id, lang = chat["chat_id"], chat["lang"]
        renaming = chat["renaming"]
        if renaming:
            self.db.run("UPDATE chats SET renaming = NULL WHERE chat_id = ?", chat_id)
        found = ADDRESS.search(text)
        if looks_secret(text):
            try:
                self.tg.call("deleteMessage", chat_id=chat_id, message_id=message["message_id"])
            except TelegramError:
                pass
            screen = t(lang, "secret"), self._home_only(lang)
        elif found:
            label = re.sub(r"^/add\b", "", (text[:found.start()] + " " + text[found.end():]).strip())
            screen = self._add(chat, found.group(), clean_name(label, NAME_LENGTH))
        elif text.startswith("/start"):
            self.tg.send(chat_id, t(lang, "hello"), MENU)
            screen = self._home(chat)
        elif text == MENU_BUTTON or text.startswith("/menu"):
            screen = self._home(chat)
        elif text.startswith("/"):
            action = {"/add": "add", "/list": "list", "/settings": "set", "/network": "net",
                      "/help": "help", "/stop": "stop"}.get(text.split()[0].split("@")[0], "home")
            screen = self._screen(chat, action, "")
        elif renaming and clean_name(text) and (watch := self._watch(chat_id, renaming)):
            self.db.run("UPDATE watches SET label = ? WHERE id = ?", clean_name(text, NAME_LENGTH), watch["id"])
            screen = self._wallet(lang, self._watch(chat_id, renaming))
        else:
            self.tg.send(chat_id, t(lang, "unknown"), MENU)
            screen = self._home(chat)
        self.tg.send(chat_id, *screen)

    def _answer(self, query):
        try:
            self.tg.call("answerCallbackQuery", callback_query_id=query["id"])
        except TelegramError:
            pass  # кнопку нажали давно, на работу это не влияет

    def _press(self, query):
        self._answer(query)
        message = query["message"]
        chat = self._chat(message["chat"]["id"], query["from"])
        action, _, value = query.get("data", "").partition(":")
        if chat["renaming"]:
            self.db.run("UPDATE chats SET renaming = NULL WHERE chat_id = ?", chat["chat_id"])
        if action == "qr" and (watch := self._watch(chat["chat_id"], value)):
            address = watch["address"]  # без названия кошелька: карточку пересылают другим людям
            self.tg.send_picture(chat["chat_id"], receive_card(address),
                                 t(chat["lang"], "receive", address=address, tail=address[-6:]))
            return
        if action in ("rep7", "rep30"):
            self._replace(chat["chat_id"], message["message_id"], (t(chat["lang"], "report_wait"), None))
        screen = self._screen(chat, action, value)
        if action == "o":  # из уведомления открываем новым сообщением, само уведомление остаётся
            self.tg.send(chat["chat_id"], *screen)
            return
        self._replace(chat["chat_id"], message["message_id"], screen)

    def _replace(self, chat_id, message_id, screen):
        try:
            self.tg.edit(chat_id, message_id, *screen)
        except TelegramError as error:
            if "not modified" in error.description:
                return
            if error.code != 400:
                raise
            self.tg.send(chat_id, *screen)

    def _watch(self, chat_id, watch_id):
        """Кошелёк этого чата. Чужой открыть или удалить нельзя."""
        if not str(watch_id).isdigit():
            return None
        return self.db.one("SELECT * FROM watches WHERE id = ? AND chat_id = ?", int(watch_id), chat_id)

    def _screen(self, chat, action, value):
        """Экран по нажатой кнопке: (текст, кнопки)."""
        chat_id, lang = chat["chat_id"], chat["lang"]
        if action in ("w", "o", "ren", "rm", "rmy", "rep", "rep7", "rep30", "qr"):
            watch = self._watch(chat_id, value)
            if not watch:
                return self._list(chat)
            label = html.escape(watch["label"])
            if action == "ren":
                self.db.run("UPDATE chats SET renaming = ? WHERE chat_id = ?", watch["id"], chat_id)
                return t(lang, "rename", label=label, n=NAME_LENGTH), inline(button(t(lang, "b_cancel"), f"w:{watch['id']}"))
            if action == "rep":
                return t(lang, "report_pick", label=label), inline(
                    [button(t(lang, "b_7"), f"rep7:{watch['id']}", "primary"), button(t(lang, "b_30"), f"rep30:{watch['id']}", "primary")],
                    button(t(lang, "b_back"), f"w:{watch['id']}"))
            if action in ("rep7", "rep30"):
                return self._report(lang, watch, int(action[3:]))
            if action == "rm":
                return t(lang, "remove", label=label), inline(
                    button(t(lang, "b_cancel"), f"w:{watch['id']}"),  # первой, чтобы двойной щелчок ничего не удалил
                    button(t(lang, "b_remove_yes"), f"rmy:{watch['id']}", "danger"))
            if action == "rmy":
                with self.db.transaction():
                    self.db.run("DELETE FROM watches WHERE id = ?", watch["id"])
                    self.db.drop_unused()
                text, keyboard = self._list(chat)
                return f"{t(lang, 'removed', label=label)}\n\n{text}", keyboard
            return self._wallet(lang, watch)
        if action == "tg" and value in ("rewards", "tokens", "net"):
            with self.db.transaction():
                self.db.run(f"UPDATE chats SET {value} = 1 - {value} WHERE chat_id = ?", chat_id)
                if value == "rewards":
                    self.db.run("UPDATE watches SET reward_sum='0', reward_count=0, reward_since=NULL WHERE chat_id = ?", chat_id)
            return self._settings(self.db.chat(chat_id))
        if action == "l" and value in LANGS:
            self.db.run("UPDATE chats SET lang = ? WHERE chat_id = ?", value, chat_id)
            return self._settings(self.db.chat(chat_id))
        if action == "lang":
            return self._languages(lang)
        if action == "mins":
            return self._amounts(chat, "min", "min", chat["min_in"], MIN_CHOICES, "any")
        if action == "min" and value.isdigit() and int(value) in MIN_CHOICES:
            self.db.run("UPDATE chats SET min_in = ? WHERE chat_id = ?", int(value), chat_id)
            return self._settings(self.db.chat(chat_id))
        if action == "stop":
            return t(lang, "wipe"), inline(button(t(lang, "b_cancel"), "set"), button(t(lang, "b_wipe_yes"), "stopy", "danger"))
        if action == "stopy":
            self.db.forget_chat(chat_id)
            return t(lang, "wiped"), None
        if action == "add":
            return t(lang, "add"), inline(button(t(lang, "b_back"), "home"))
        if action == "help":
            return t(lang, "help"), self._home_only(lang)
        simple = {"list": self._list, "set": self._settings, "net": self._network}
        return simple.get(action, self._home)(chat)

    # ------------------------------------------------ экраны

    @staticmethod
    def _home_only(lang):
        return inline(button(t(lang, "b_home"), "home"))

    @staticmethod
    def _languages(lang):
        rows = [button(f"{texts['flag']} {texts['name']}{' ✓' if code == lang else ''}", f"l:{code}",
                       "primary" if code == lang else None) for code, texts in LANGS.items()]
        return t(lang, "lang"), inline(*[rows[i:i + 2] for i in range(0, len(rows), 2)], button(t(lang, "b_back"), "set"))

    @staticmethod
    def _amounts(chat, title, action, current, choices, zero):
        """Выбор суммы: порог поступлений или крупных переводов."""
        lang = chat["lang"]
        rows = [button((t(lang, "from_amount", amount=format_units(c)) if c else t(lang, zero)) + (" ✓" if c == current else ""),
                       f"{action}:{c}", "primary" if c == current else None) for c in choices]
        return t(lang, title), inline(*[rows[i:i + 2] for i in range(0, len(rows), 2)], button(t(lang, "b_back"), "set"))

    @staticmethod
    def _toggle(chat, key):
        lang = chat["lang"]
        return button(t(lang, f"s_{key}", state=t(lang, "on" if chat[key] else "off")), f"tg:{key}",
                      "success" if chat[key] else None)

    def _home(self, chat):
        lang, count = chat["lang"], len(self.db.watches(chat["chat_id"]))
        last = [button(t(lang, "b_net"), "net"), button(t(lang, "b_set"), "set")]
        group = link(t(lang, "b_group"), f"https://t.me/{self.username}?startgroup=watch")
        if not count:
            return t(lang, "home_empty"), inline(button(t(lang, "b_add"), "add", "success"), last, group, button(t(lang, "b_help"), "help"))
        state = lambda value: t(lang, "on" if value else "off")
        text = t(lang, "home", count=count, limit=MAX_WALLETS, rewards=state(chat["rewards"]), tokens=state(chat["tokens"]))
        return text, inline(button(t(lang, "b_list"), "list", "primary"), button(t(lang, "b_add"), "add"),
                            last, group, button(t(lang, "b_help"), "help"))

    def _list(self, chat):
        lang, watches = chat["lang"], self.db.watches(chat["chat_id"])
        if not watches:
            return self._home(chat)

        def balance(watch):
            try:
                return int(self.api.account(watch["address"])[0]["spendable"])
            except ExplorerError as error:
                log.warning("API MFCoin (список): %s", error)
                return None

        balances = list(self.pool.map(balance, watches))
        rows = [button(w["label"] + (f" · {format_units(b, places=2)} MFC" if b is not None else f" · …{w['address'][-6:]}"),
                       f"w:{w['id']}") for w, b in zip(watches, balances)]
        text = t(lang, "list_plain") if None in balances else t(lang, "list", total=format_units(sum(balances)))
        return text, inline(*rows, button(t(lang, "b_add"), "add", "success"),
                            [button(t(lang, "b_refresh"), "list"), button(t(lang, "b_home"), "home")])

    def _wallet(self, lang, watch, note=None, data=None):
        watch_id = watch["id"]
        bottom = [button(t(lang, "b_list"), "list"), button(t(lang, "b_home"), "home")]
        try:
            account, events = data or self.api.account(watch["address"])
            assets = self.api.account_assets(watch["address"])
        except ExplorerError as error:
            log.warning("API MFCoin (кошелёк): %s", error)
            return t(lang, "unavailable"), inline(button(t(lang, "b_refresh"), f"w:{watch_id}", "primary"), bottom)
        parts = [note] if note else []
        parts.append(f"👛 <b>{html.escape(watch['label'])}</b>\n<code>{watch['address']}</code>")
        money = f"💰 <b>{format_units(account['spendable'])} MFC</b>"
        if int(account["reserved"]):
            money += "\n" + t(lang, "reserved", amount=format_units(account["reserved"]))
        parts.append(money)
        if assets:
            lines = [f"{format_units(a['balance'], a['decimals'])} {token_unit(a.get('symbol'), a['assetId'])} #{a['assetId']}"
                     for a in assets[:15]]
            parts.append(f"{t(lang, 'tokens')}\n<blockquote>" + "\n".join(lines) + "</blockquote>")
        recent = []
        for event in reversed(events):
            if event["kind"] not in ("transfer", "deposit"):
                continue
            outgoing = event.get("fromAccount") == watch["account"]
            icon = "⛏ +" if event["kind"] == "deposit" else "📤 −" if outgoing else "📥 +"
            recent.append(f"{icon}{format_units(event['amount'])} MFC · {event_time(event):%d.%m %H:%M}")
        if recent:
            parts.append(f"{t(lang, 'recent')}\n<blockquote>" + "\n".join(recent[:RECENT]) + "</blockquote>")
        moment = datetime.fromtimestamp(self.clock(), timezone.utc)
        parts.append(f"<i>{t(lang, 'updated', time=f'{moment:%H:%M:%S}')}</i>")
        return "\n\n".join(parts), inline(
            [button(t(lang, "b_receive"), f"qr:{watch_id}", "success"), button(t(lang, "b_report"), f"rep:{watch_id}", "primary")],
            [button(t(lang, "b_refresh"), f"w:{watch_id}"), button(t(lang, "b_rename"), f"ren:{watch_id}")],
            [copy(t(lang, "b_copy"), watch["address"]), link(t(lang, "b_explorer"), f"{self.web}/#/account/{watch['account']}")],
            button(t(lang, "b_remove"), f"rm:{watch_id}"), bottom)

    def _report(self, lang, watch, days):
        back = inline([button(t(lang, "b_7"), f"rep7:{watch['id']}"), button(t(lang, "b_30"), f"rep30:{watch['id']}")],
                      button(t(lang, "b_back"), f"w:{watch['id']}"))
        try:
            with self.reports:
                events, cut = self.api.history(watch["address"], self.clock() - days * 86400)
        except ExplorerError as error:
            log.warning("API MFCoin (отчёт): %s", error)
            return t(lang, "unavailable"), back
        me = watch["account"]
        came, went, rewards, fees, paid = [], [], [], [], {}
        for event in events:
            amount, kind = int(event["amount"]), event["kind"]
            if kind == "deposit":
                rewards.append(amount)
            elif kind == "withdraw":
                fees.append(amount)
                paid[event.get("extrinsicHash")] = 0
            elif kind == "transfer" and event.get("fromAccount") != event.get("toAccount"):
                if event.get("fromAccount") == me:
                    went.append(amount)
                    paid.setdefault(event.get("extrinsicHash"), int(event.get("fee") or 0))
                else:
                    came.append(amount)
        # Комиссия бывает отдельной записью или полем перевода. Считаем её один раз.
        fee = sum(fees) + sum(paid.values())
        total = sum(came) + sum(rewards) - sum(went) - fee
        signed = lambda value, sign: (sign if value else "") + format_units(value)
        text = t(lang, "report", days=days, label=html.escape(watch["label"]),
                 came=signed(sum(came), "+"), came_n=len(came), went=signed(sum(went), "−"), went_n=len(went),
                 rewards=signed(sum(rewards), "+"), rewards_n=len(rewards), fees=signed(fee, "−"),
                 total=signed(abs(total), "+" if total > 0 else "−"))
        return text + (f"\n\n{t(lang, 'report_cut', since=f'{cut:%d.%m %H:%M}')}" if cut else ""), back

    def _add(self, chat, address, label):
        chat_id, lang = chat["chat_id"], chat["lang"]
        watches = self.db.watches(chat_id)
        again = inline(button(t(lang, "b_home"), "home"))
        try:
            account = decode_address(address)
        except AddressError as error:
            return t(lang, "testnet" if error.code == "testnet" else "bad_address"), again
        same = next((w for w in watches if w["account"] == account), None)
        if same:
            return self._wallet(lang, same, t(lang, "duplicate"))
        if len(watches) >= MAX_WALLETS:
            return t(lang, "limit", n=MAX_WALLETS), inline(button(t(lang, "b_list"), "list", "primary"))
        try:
            data = self.api.account(address)
            tokens = self.api.asset_events(address)
        except ExplorerError as error:
            log.warning("API MFCoin (добавление): %s", error)
            return t(lang, "unavailable"), again
        if not label:
            used = {w["label"] for w in watches}
            label = next(name for n in range(1, MAX_WALLETS + 2) if (name := t(lang, "wallet_n", n=n)) not in used)
        newest = lambda items: int(items[-1]["id"]) if items else 0
        self.db.add_watch(chat_id, account, address, label, newest(data[1]), newest(tokens))
        watch = self.db.one("SELECT * FROM watches WHERE chat_id = ? AND account = ?", chat_id, account)
        return self._wallet(lang, watch, t(lang, "added"), data)

    def _settings(self, chat):
        lang = chat["lang"]
        least = t(lang, "from_amount", amount=format_units(chat["min_in"])) if chat["min_in"] else t(lang, "any")
        return t(lang, "settings"), inline(
            button(t(lang, "s_min", value=least), "mins"), self._toggle(chat, "rewards"),
            self._toggle(chat, "tokens"), self._toggle(chat, "net"), button(t(lang, "s_lang", name=LANGS[lang]["name"]), "lang"),
            button(t(lang, "b_wipe"), "stop"), button(t(lang, "b_home"), "home"))

    def _network(self, chat):
        lang = chat["lang"]
        keyboard = inline(button(t(lang, "b_refresh"), "net", "primary"), button(t(lang, "b_home"), "home"))
        try:
            best, finalized, peers, updated = self.api.status()
        except ExplorerError as error:
            log.warning("API MFCoin (сеть): %s", error)
            return t(lang, "unavailable"), keyboard
        minutes = int((self.clock() - updated) // 60)
        verdict = (t(lang, "net_lag", n=best - finalized) if best - finalized > LAG_BLOCKS
                   else t(lang, "net_late", n=minutes) if minutes >= 5 else t(lang, "net_ok"))
        return t(lang, "net", verdict=verdict, best=format_units(best, 0), finalized=format_units(finalized, 0), peers=peers), keyboard
