"""Проверка бота на поддельных серверах Telegram и MFCoin. Запуск: python -m unittest discover tests"""
import json
import os
import re
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import bot  # noqa: E402
import card  # noqa: E402
from dialog import MENU_BUTTON, Dialog, looks_secret  # noqa: E402
from mfc import AddressError, Explorer, clean_name, decode_address, format_units  # noqa: E402
from storage import Storage  # noqa: E402
from telegram import Telegram  # noqa: E402
from texts import EN, LANGS  # noqa: E402
from watcher import Notices, Watcher, imitates_mfc  # noqa: E402

# Контрольные примеры из официального репозитория mfcoin-2/packages/address/test-vectors.json
A = "mfcx1qr0q6mcy33zau35pvz8qnt87z02mzmrp04ehd7n0d4m67rg8c4axwm22jed"
B = "mfcx1qphr6h9xvpw9rna9wu4acjvj2a7wk3h0apy2k8xkgjq37ugtaqy9v09h0q9"
C = "mfcx1qr8vd8a5y8x6px8du3frxr6zdlgdf6jw34025ljk29p69v56s2yncqe7d6c"
A_TEST = "tmfcx1qr0q6mcy33zau35pvz8qnt87z02mzmrp04ehd7n0d4m67rg8c4axwyt737x"
VECTORS = {
    A: "0xde0d6f048c45de4681608e09acfe13d5b16c617d7376fa6f6d77af0d07c57a67",
    B: "0x6e3d5ca6605c51cfa5772bdc4992577ceb46efe848ab1cd644811f710be80856",
    C: "0xcec69fb421cda098ede452330f426fd0d4ea4e8d5eaa7e565143a2b29a82893c",
}
TOKEN = "123456:" + "x" * 35


def now(ago=0):
    return datetime.fromtimestamp(time.time() - ago, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def check_markup(text, keyboard):
    """То же, на чём Telegram отклонил бы сообщение: незакрытые теги, длина, кнопки."""
    opened = []
    for closing, tag in re.findall(r"<(/?)(\w+)[^>]*>", text):
        if closing:
            assert opened and opened.pop() == tag, text
        else:
            assert tag in ("b", "i", "code", "blockquote", "a"), tag
            opened.append(tag)
    assert not opened and 0 < len(text) <= 4096, text
    for row in (keyboard or {}).get("inline_keyboard", []):
        assert 1 <= len(row) <= 8
        for key in row:
            assert key["text"] and len(set(key) & {"callback_data", "url", "copy_text"}) == 1, key
            assert len(key.get("callback_data", "").encode()) <= 64
            assert key.get("style") in (None, "primary", "success", "danger")


class Chain:
    """Поддельный эксплорер: поля и порядок как у https://mf.life/api/mainnet-explorer."""

    def __init__(self):
        self.events, self.asset_log, self.down, self.requests = [], [], False, 0
        self.lag, self.age = 1, 0
        self.assets = [self.asset(11, "MF-BTC", "MFB", 6)]
        for _ in range(3):
            self.add("deposit", None, A, 856164383561)

    @staticmethod
    def asset(asset_id, name, symbol, decimals):
        return {"assetId": asset_id, "name": name, "symbol": symbol, "decimals": decimals,
                "supply": "21000000000000", "destroyed": False, "balance": "20944000000000"}

    def add(self, kind, sender, receiver, amount, fee=None, tx="b", days_ago=0):
        self.events.append({
            "id": str(2738000 + len(self.events)), "blockNumber": 462906, "blockHash": "0x" + "a" * 64,
            "extrinsicHash": None if kind == "deposit" else "0x" + tx * 64, "kind": kind,
            "fromAccount": VECTORS.get(sender), "fromAddress": sender,
            "toAccount": VECTORS.get(receiver), "toAddress": receiver,
            "amount": str(amount), "fee": fee, "asset": "MFC", "timestamp": now(days_ago * 86400), "status": "finalized"})

    def add_asset(self, kind, sender, receiver, amount, symbol="MFB", name="MF-BTC"):
        self.asset_log.append({
            "id": str(57 + len(self.asset_log)), "blockNumber": 422243, "blockHash": "0x" + "a" * 64,
            "extrinsicHash": "0x" + "c" * 64, "assetId": 11, "assetName": name, "assetSymbol": symbol,
            "assetDecimals": 6, "kind": kind, "fromAccount": VECTORS.get(sender), "fromAddress": sender,
            "toAccount": VECTORS.get(receiver), "toAddress": receiver, "amount": amount and str(amount),
            "fee": "1552028593", "details": None, "timestamp": now()})

    @staticmethod
    def page(items, query, key):
        limit = min(int(query.get("limit", 50)), 50)
        if "after" in query:
            items = [i for i in items if int(i["id"]) > int(query["after"])]
            chosen, newer = items[:limit], len(items) > limit
        elif "before" in query:
            items = [i for i in items if int(i["id"]) < int(query["before"])]
            return {key: items[-limit:][::-1], "hasNewer": True, "hasOlder": len(items) > limit}
        else:
            chosen, newer = items[-limit:], False
        return {key: chosen[::-1], "hasNewer": newer, "hasOlder": len(items) > limit}

    def get(self, path, query):
        self.requests += 1
        if self.down:
            return 503, {}
        parts = path.strip("/").split("/")
        if parts == ["activity"]:
            return 200, self.page(self.events, query, "balanceEvents")
        if parts == ["assets"]:
            return 200, {"assets": self.assets[::-1]}
        if parts == ["status"]:
            return 200, {"network": "Main Net", "node": {"bestNumber": 463092, "finalizedNumber": 463092 - self.lag, "peers": "0x49"},
                         "indexed": {"finalizedNumber": 99, "updatedAt": now(self.age)}}
        account = VECTORS[parts[1]]
        own = lambda log: [e for e in log if account in (e["fromAccount"], e["toAccount"])]
        if parts[2:] == ["activity"]:
            return 200, self.page(own(self.events), query, "balanceEvents")
        if parts[2:] == ["asset-activity"]:
            return 200, self.page(own(self.asset_log), query, "assetEvents")
        if parts[2:] == ["assets"]:
            return 200, {"assets": self.assets}
        return 200, {"account": {"free": "0", "spendable": "231327236854244", "reserved": "100010900000000"},
                     **self.page(own(self.events), query, "balanceEvents")}


class FakeTelegram:
    def __init__(self):
        self.updates, self.sent, self.calls, self.fail, self.keyboards = [], [], [], [], []

    def post(self, method, body):
        self.calls.append((method, body))
        if method == "getUpdates":
            for _ in range(20):
                fresh = [u for u in self.updates if u["update_id"] >= body.get("offset", 0)]
                if fresh:
                    return 200, {"ok": True, "result": fresh}
                time.sleep(0.05)
            return 200, {"ok": True, "result": []}
        if method == "getChatAdministrators":
            return 200, {"ok": True, "result": [{"user": {"id": 77}, "status": "creator"}]}
        if method in ("sendMessage", "editMessageText"):
            if self.fail:
                code, payload = self.fail.pop(0)
                return code, {"ok": False, **payload}
            check_markup(body["text"], body.get("reply_markup"))
            self.keyboards.append(body.get("reply_markup"))
            self.sent.append((body["chat_id"], body["text"]))
        return 200, {"ok": True, "result": {"message_id": 1, "username": "test_bot"}}

    def _push(self, **update):
        self.updates.append({"update_id": 500 + len(self.updates), **update})

    def write(self, chat_id, text, lang="ru"):
        self._push(message={"message_id": 7, "chat": {"id": chat_id, "type": "private"},
                            "from": {"id": chat_id, "language_code": lang}, "text": text})

    def group(self, chat_id, user_id, text, **extra):
        self._push(message={"message_id": 7, "chat": {"id": chat_id, "type": "supergroup"},
                            "from": {"id": user_id, "language_code": "ru"}, "text": text, **extra})

    def group_press(self, chat_id, user_id, data):
        self._push(callback_query={"id": "1", "data": data, "from": {"id": user_id, "language_code": "ru"},
                                   "message": {"message_id": 1, "chat": {"id": chat_id, "type": "supergroup"}}})

    def member(self, chat_id, old, new):
        self._push(my_chat_member={"chat": {"id": chat_id, "type": "supergroup"}, "from": {"id": 77, "language_code": "ru"},
                                   "old_chat_member": {"status": old}, "new_chat_member": {"status": new}})

    def press(self, chat_id, data):
        self._push(callback_query={"id": "1", "data": data, "from": {"id": chat_id, "language_code": "ru"},
                                   "message": {"message_id": 1, "chat": {"id": chat_id, "type": "private"}}})


def serve(chain, telegram):
    class Handler(BaseHTTPRequestHandler):
        def _reply(self, code, body):
            data = json.dumps(body).encode()
            self.send_response(code)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except OSError:
                pass

        def do_GET(self):
            url = urlparse(self.path)
            self._reply(*chain.get(url.path, {k: v[0] for k, v in parse_qs(url.query).items()}))

        def do_POST(self):
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            body = json.loads(raw) if "json" in self.headers["Content-Type"] else {"raw": raw}
            self._reply(*telegram.post(self.path.rsplit("/", 1)[1], body))

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}"


class Units(unittest.TestCase):
    def test_addresses(self):
        for address, account in VECTORS.items():
            self.assertEqual(decode_address(address), account)
            for i in range(5, len(address)):  # любая опечатка в одном символе видна
                typo = address[:i] + ("q" if address[i] != "q" else "p") + address[i + 1:]
                with self.assertRaises(AddressError):
                    decode_address(typo)
        with self.assertRaises(AddressError) as caught:
            decode_address(A_TEST)
        self.assertEqual(caught.exception.code, "testnet")

    def test_amounts(self):
        for raw, decimals, expected in (
            ("1500000000000", 12, "1.5"), ("0", 12, "0"), ("1", 12, "0.000000000001"),
            ("220068714291947351", 12, "220 068.714291"), ("262000", 0, "262 000"), ("999999999999", 12, "0.999999"),
        ):
            self.assertEqual(format_units(raw, decimals), expected)

    def test_texts_match(self):
        fields = lambda s: sorted(set(re.findall(r"{(\w+)}", s)))
        tags = lambda s: re.findall(r"</?\w+>", s)
        for code, texts in LANGS.items():
            self.assertEqual(texts.keys(), EN.keys(), code)
            for key in EN:
                self.assertEqual(fields(texts[key]), fields(EN[key]), (code, key))
                self.assertEqual(tags(texts[key]), tags(EN[key]), (code, key))
                self.assertLessEqual(len(texts["about"]), 512)
                self.assertLessEqual(len(texts["about_short"]), 120)

    def test_names_and_secrets(self):
        self.assertEqual(clean_name("a\u202eb\u200b\n c"), "ab c")
        self.assertTrue(imitates_mfc("МFС"))
        self.assertFalse(imitates_mfc("MF-BTC", "MFB"))
        self.assertTrue(looks_secret("Apple " + "river " * 11))
        self.assertTrue(looks_secret("0x" + "ab" * 32))
        self.assertFalse(looks_secret(A + " мой кошелёк"))


class Logic(unittest.TestCase):
    def setUp(self):
        self.chain, self.tg = Chain(), FakeTelegram()
        self.server, url = serve(self.chain, self.tg)
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        self.time = time.time()
        clock = lambda: self.time
        self.db = Storage(":memory:")
        self.addCleanup(self.db.db.close)
        api, self.client = Explorer(url, per_second=10**6), Telegram(TOKEN, url)
        self.watcher = Watcher(self.db, api, Notices("https://mf.life/mainnet-explorer"), clock)
        self.dialog = Dialog(self.db, api, self.client, "https://mf.life/mainnet-explorer", "test_bot", clock)
        self.addCleanup(self.dialog.pool.shutdown)
        self.watcher.round()

    def say(self, chat_id, text, lang="ru"):
        self.tg.write(chat_id, text, lang)
        self.dialog.handle(self.tg.updates[-1])
        return self.tg.sent[-1][1]

    def press(self, chat_id, data):
        self.tg.press(chat_id, data)
        self.dialog.handle(self.tg.updates[-1])
        return self.tg.sent[-1][1]

    def do(self, method, *args, **extra):
        """Действие в группе. Возвращает то, что бот написал в ответ."""
        before = len(self.tg.sent)
        getattr(self.tg, method)(*args, **extra)
        self.dialog.handle(self.tg.updates[-1])
        return [text for _, text in self.tg.sent[before:]]

    def news(self):
        """Один круг слежения и всё, что бот после него отправил."""
        before = len(self.tg.sent)
        self.watcher.round()
        while bot.deliver_one(self.db, self.client):
            pass
        return self.tg.sent[before:]

    def test_transfer_both_sides(self):
        self.say(1, f"{A} Мой <b>")
        self.say(2, B, "en")
        self.assertEqual(self.news(), [])  # старые события не присылаем
        self.chain.add("transfer", A, B, 50 * 10**12)
        self.chain.add("withdraw", A, None, 10**9)
        sent = dict(self.news())
        self.assertIn("📤 <b>−50 MFC", sent[1])
        self.assertIn(B, sent[1])
        self.assertIn("Мой &lt;b&gt;", sent[1])
        self.assertIn("📥 <b>+50 MFC", sent[2])
        self.assertIn("Received", sent[2])
        self.assertIn("#/tx/0xbbb", json.dumps(self.tg.keyboards[-1]))
        self.assertEqual(self.news(), [])  # без повторов

    def test_between_own_wallets_once(self):
        self.say(1, A)
        self.say(1, B)
        self.chain.add("transfer", A, B, 10**12)
        self.chain.add_asset("transfer", A, B, 5_000_000)
        sent = [text for _, text in self.news()]
        self.assertEqual(len(sent), 2)
        self.assertTrue(all("Между вашими" in text for text in sent))

    def test_catch_up_many_pages(self):
        self.say(1, A)
        for i in range(170):
            self.chain.add("transfer", B, A, (i + 1) * 10**12)
        sent = self.news()
        self.assertEqual(len(sent), 170)
        self.assertIn("+1 MFC", sent[0][1])
        self.assertIn("+170 MFC", sent[-1][1])

    def test_rewards_hourly(self):
        self.assertIn("⛏ +0.856164 MFC", self.say(1, A))
        self.chain.add("deposit", None, A, 10**12)
        self.assertEqual(self.news(), [])
        self.press(1, "tg:rewards")
        for _ in range(3):
            self.chain.add("deposit", None, A, 5 * 10**11)
        self.assertEqual(self.news(), [])
        self.time += 3601
        ((_, text),) = self.news()
        self.assertIn("+1.5 MFC", text)
        self.assertIn("Начислений: 3", text)
        self.time += 3601
        self.assertEqual(self.news(), [])

    def test_tokens(self):
        self.chain.add_asset("transfer", B, A, 1)
        self.say(1, A)
        self.assertEqual(self.news(), [])
        self.chain.add_asset("transfer", B, A, 55_000_000_000)
        self.chain.add_asset("metadataSet", None, None, None)
        self.chain.add_asset("transfer", B, A, 1_000_000, symbol="MFC", name="<a href='x'>")
        first, second = [text for _, text in self.news()]
        self.assertIn("+55 000 <code>MFB</code> #11", first)
        self.assertNotIn("⚠️", first)
        self.assertIn("⚠️", second)

    def test_new_token(self):
        self.say(1, "/start")
        self.press(1, "tg:tokens")
        self.chain.assets.append(Chain.asset(12, "", "", 0))
        self.time += 61
        self.assertEqual(self.news(), [])  # ждём, пока впишут название
        self.chain.assets[-1].update(name="Cat <coin>", symbol="CAT")
        self.time += 61
        ((_, text),) = self.news()
        self.assertIn("Cat &lt;coin&gt;", text)
        self.time += 61
        self.assertEqual(self.news(), [])

    def test_explorer_outage(self):
        self.say(1, A)
        self.chain.down = True
        self.chain.add("transfer", B, A, 10**12)
        self.assertEqual(self.news(), [])
        self.assertIn("не отвечает", self.say(1, B))
        self.assertIn("не отвечает", self.say(1, "/network"))
        self.chain.down = False
        self.assertEqual(len(self.news()), 1)

    def test_telegram_errors(self):
        self.say(1, A)
        self.chain.add("transfer", B, A, 10**12)
        self.tg.fail = [(429, {"parameters": {"retry_after": 1}, "description": "Too Many Requests"})]
        self.assertEqual(self.news(), [])
        time.sleep(1.1)
        self.assertEqual(len(self.news()), 1)
        self.chain.add("transfer", B, A, 10**12)
        self.tg.fail = [(403, {"description": "Forbidden: bot was blocked by the user"})]
        self.news()
        self.assertEqual(len(self.db.all("SELECT * FROM chats")), 0)
        self.assertEqual(len(self.db.all("SELECT * FROM asset_cursors")), 0)

    def test_dialog(self):
        self.assertIn("ни за чем не следите", self.say(1, "/start"))
        self.assertIn("тестовой", self.say(1, A_TEST))
        self.assertIn("опечатка", self.say(1, A[:-1] + "q"))
        self.say(1, "привет")
        self.assertIn("Не понял", self.tg.sent[-2][1])
        card = self.say(1, "/add " + A + " Копилка")
        for part in ("слежу за этим", "Копилка", "231.327236 MFC", "В резерве: 100.0109 MFC", "20 944 000 <code>MFB</code> #11"):
            self.assertIn(part, card)
        self.assertIn("уже слежу", self.say(1, A))
        self.assertIn("Кошельков: <b>1</b>", self.say(1, MENU_BUTTON))
        self.assertIn("Всего: <b>231.327236 MFC", self.press(1, "list"))
        self.assertIn("Копилка · 231.32 MFC", json.dumps(self.tg.keyboards[-1], ensure_ascii=False))
        self.assertIn("Всё работает", self.press(1, "net"))
        self.assertIn("вопросы", self.press(1, "help"))

    def test_rename_and_remove(self):
        self.say(1, A)
        watch = self.db.watches(1)[0]["id"]
        self.press(1, f"ren:{watch}")
        self.assertIn("Зарплата &amp; &lt;b&gt;", self.say(1, "Зарплата & <b>"))
        self.press(1, f"ren:{watch}")
        self.press(1, f"w:{watch}")  # отмена: следующее сообщение уже не название
        self.say(1, "просто текст")
        self.assertEqual(self.db.watches(1)[0]["label"], "Зарплата & <b>")
        self.say(2, "/start")
        for action in ("w", "o", "ren", "rm", "rmy", "rep", "rep7", "qr"):  # чужой кошелёк недоступен
            self.assertNotIn(A, self.press(2, f"{action}:{watch}"))
        self.assertEqual(len(self.db.watches(1)), 1)
        self.assertIn("Перестать следить", self.press(1, f"rm:{watch}"))
        self.assertEqual(len(self.db.watches(1)), 1)
        self.assertIn("Больше не слежу", self.press(1, f"rmy:{watch}"))
        self.assertEqual(self.db.watches(1), [])

    def test_every_screen_in_every_language(self):
        self.say(1, A)
        watch = self.db.watches(1)[0]["id"]
        for code, texts in LANGS.items():
            self.press(1, f"l:{code}")
            for data in ("home", "add", "list", "set", "lang", "net", "help", "stop", f"w:{watch}", f"o:{watch}", "mins", "tg:net",
                         f"rep:{watch}", f"rep7:{watch}", f"rep30:{watch}", f"qr:{watch}", "tg:net",
                         f"ren:{watch}", f"rm:{watch}", "tg:rewards", "tg:rewards", "нет такой", "w:x"):
                self.press(1, data)
            self.press(1, "set")
            self.assertIn(texts["name"], json.dumps(self.tg.keyboards[-1], ensure_ascii=False))
            self.chain.add("transfer", B, A, 10**12)
            self.assertIn(texts["in"], self.news()[0][1])
        self.press(1, "stopy")
        self.assertIsNone(self.db.one("SELECT * FROM chats WHERE chat_id = 1"))
        for chat_id, code, word in ((10, "es-MX", "Hola"), (11, "zh-hans", "你好"), (12, "de", "Hi!"), (13, "uk", "Привет")):
            self.say(chat_id, "/start", code)
            self.assertIn(word, self.tg.sent[-2][1])

    def test_minimum_amount(self):
        self.say(1, A)
        self.press(1, "min:1000000000000")
        self.assertIn("от 1 MFC", json.dumps(self.tg.keyboards[-1], ensure_ascii=False))
        self.press(1, "min:5")  # такой суммы в списке нет
        self.chain.add("transfer", B, A, 10**12 - 1)
        self.assertEqual(self.news(), [])
        self.chain.add("transfer", B, A, 10**12)
        self.chain.add("transfer", A, B, 5)  # отправку показываем при любом пороге
        self.assertEqual(["+1 MFC" in text for _, text in self.news()], [True, False])

    def test_report(self):
        self.chain.events.clear()
        self.chain.add("transfer", B, A, 999 * 10**12, days_ago=20)
        for _ in range(120):  # несколько страниц
            self.chain.add("deposit", None, A, 10**12, days_ago=3)
        self.chain.add("transfer", B, A, 50 * 10**12, days_ago=2)
        self.chain.add("withdraw", A, None, 10**10, tx="c", days_ago=1)
        self.chain.add("transfer", A, B, 20 * 10**12, fee=str(10**10), tx="c", days_ago=1)  # комиссия уже учтена выше
        self.chain.add("transfer", A, B, 10**12, fee=str(2 * 10**10), tx="d", days_ago=1)   # комиссия только здесь
        self.say(1, A)
        watch = self.db.watches(1)[0]["id"]
        week = self.press(1, f"rep7:{watch}")
        for part in ("+50 MFC</b> (1)", "−21 MFC</b> (2)", "+120 MFC</b> (120)", "Комиссии: <b>−0.03 MFC", "Итог: <b>+148.97 MFC"):
            self.assertIn(part, week)
        self.assertIn("+1 049 MFC</b> (2)", self.press(1, f"rep30:{watch}"))
        self.say(1, C)
        self.assertIn("Пришло: <b>0 MFC</b> (0)", self.press(1, f"rep7:{self.db.watches(1)[1]['id']}"))
        events, cut = self.dialog.api.history(A, 0, max_pages=1)
        self.assertEqual((len(events), bool(cut)), (50, True))

    def test_receive_card(self):
        self.say(1, A + " Секретное имя")
        self.press(1, f"qr:{self.db.watches(1)[0]['id']}")
        method, body = self.tg.calls[-1]
        self.assertEqual(method, "sendPhoto")
        self.assertIn(A.encode(), body["raw"])
        self.assertIn(b"\x89PNG", body["raw"])
        self.assertNotIn("Секретное".encode(), body["raw"])
        self.assertEqual(len(card.qr_matrix(A)), 37)

    def test_group(self):
        (hello,) = self.do("member", -5, "left", "member")
        self.assertIn("от 100 MFC", hello)
        self.assertEqual(self.news(), [])
        self.chain.add("transfer", A, B, 99 * 10**12)
        self.chain.add("transfer", A, B, 100 * 10**12)
        ((chat_id, text),) = self.news()
        self.assertEqual(chat_id, -5)
        self.assertIn("🐋 <b>100 MFC", text)
        # обычные сообщения, адреса и чужие команды бот не трогает
        for words in (A, "apple " * 12, "/start@test_bot watch", "/settings@other_bot", "/list", "привет"):
            self.assertEqual(self.do("group", -5, 77, words), [])
        self.assertEqual(self.db.watches(-5), [])
        # настройки только для администраторов
        self.assertIn("только администраторы", self.do("group", -5, 8, "/settings")[0])
        self.assertEqual(self.do("group_press", -5, 8, "big:0"), [])
        self.assertEqual(self.db.chat(-5)["big"], 100 * 10**12)
        self.assertIn("Настройки группы", self.do("group", -5, 77, "/settings@Test_bot")[0])
        self.assertIn("Настройки группы", self.do("group", -5, 1087968824, "/settings", sender_chat={"id": -5})[0])
        for data in ("bigs", "lang", "tg:tokens", "tg:net", "l:zh", "set", "нет такой", "stopy", "big:x"):
            self.assertEqual(len(self.do("group_press", -5, 77, data)), 1)
        self.assertEqual(tuple(self.db.chat(-5))[1:4], ("zh", 0, 0))
        self.do("group_press", -5, 77, "big:0")
        self.chain.add("transfer", A, B, 10**18)
        self.assertEqual(self.news(), [])
        self.do("member", -5, "member", "kicked")
        self.assertIsNone(self.db.one("SELECT * FROM chats WHERE chat_id = -5"))

    def test_group_uses_language_of_the_person_who_added_the_bot(self):
        self.say(77, "/start")
        self.press(77, "l:es")
        self.assertIn("Hola a todos", self.do("member", -6, "left", "member")[0])

    def test_group_flood_topic_and_new_number(self):
        self.do("member", -5, "left", "member")
        self.watcher.round()
        self.do("group", -5, 77, "/settings", message_thread_id=9, is_topic_message=True)
        for _ in range(30):
            self.chain.add("transfer", A, B, 10**16)
        self.chain.add("transfer", A, B, 10**16, days_ago=1)
        self.assertEqual(len(self.news()), 20)
        self.assertEqual(self.tg.calls[-1][1]["message_thread_id"], 9)
        self.time += 3601
        self.chain.add("transfer", A, B, 10**16)
        self.tg.fail = [(400, {"description": "upgraded", "parameters": {"migrate_to_chat_id": -100}})]
        self.assertEqual([chat_id for chat_id, _ in self.news()], [-100])
        self.assertEqual([row["chat_id"] for row in self.db.all("SELECT * FROM chats")], [-100])

    def test_network_alarm(self):
        self.say(1, "/start")
        self.press(1, "tg:net")

        def minutes(count):
            sent = []
            for _ in range(count):
                self.time += 61
                self.chain.age -= 61  # данные свежие относительно сдвинутых часов
                sent += [text for _, text in self.news()]
            return sent

        self.assertEqual(minutes(4), [])
        self.chain.lag = 500
        self.assertEqual(minutes(2), [])
        self.chain.lag = 1
        self.assertEqual(minutes(3), [])  # короткая заминка – не сбой
        self.chain.lag = 500
        (text,) = minutes(6)
        self.assertIn("500 блоков", text)
        self.chain.lag = 1
        (text,) = minutes(6)
        self.assertIn("снова работает", text)
        self.chain.age += 1200
        (text,) = minutes(4)
        self.assertIn("не обновляются", text)

    def test_wallet_limit(self):
        for number in range(10):
            self.db.chat(1)
            self.db.add_watch(1, f"0x{number:064x}", A, f"К{number}", 0, 0)
        self.assertIn("максимум", self.say(1, B))

    def test_old_database_is_upgraded(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder, "bot.db"))
            old = sqlite3.connect(path)
            old.executescript("""
                CREATE TABLE chats (chat_id INTEGER PRIMARY KEY, lang TEXT NOT NULL,
                  rewards INTEGER NOT NULL DEFAULT 0, tokens INTEGER NOT NULL DEFAULT 0);
                CREATE TABLE outbox (id INTEGER PRIMARY KEY AUTOINCREMENT, chat_id INTEGER NOT NULL,
                  text TEXT NOT NULL, not_before REAL NOT NULL DEFAULT 0);
                INSERT INTO chats VALUES (5, 'ru', 1, 0); INSERT INTO outbox(chat_id, text) VALUES (5, 'старое');""")
            old.close()
            for _ in range(2):
                fresh = Storage(path)
                self.assertEqual(fresh.chat(5)["rewards"], 1)
                self.assertIsNone(fresh.next_message()["keyboard"])
                fresh.db.close()

    def test_secret_is_removed(self):
        self.assertIn("🚨", self.say(1, "apple " * 12))
        self.assertIn("deleteMessage", [method for method, _ in self.tg.calls])
        self.assertNotIn("apple", "\n".join(self.db.db.iterdump()))


class WholeProgram(unittest.TestCase):
    def test_real_process_with_restart(self):
        chain, telegram = Chain(), FakeTelegram()
        server, url = serve(chain, telegram)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        env = {**os.environ, "BOT_TOKEN": TOKEN, "TELEGRAM_API": url, "MFC_API": url,
               "DB_PATH": str(Path(folder.name, "bot.db")), "POLL_SECONDS": "5", "NO_PROXY": "127.0.0.1"}
        command = [sys.executable, str(ROOT / "bot.py")]
        wait = lambda ready, limit=20: next((True for _ in range(limit * 10) if ready() or time.sleep(0.1)), False)

        self.assertEqual(subprocess.run([*command, "--check"], env=env, capture_output=True).returncode, 0)
        first = subprocess.Popen(command, env=env, stderr=subprocess.PIPE)
        try:
            telegram.write(1, A)
            self.assertTrue(wait(lambda: any("слежу" in text for _, text in telegram.sent)))
            self.assertTrue(wait(lambda: any(b"JFIF" in body.get("raw", b"") for _, body in telegram.calls)))
            commands = [body["language_code"] for method, body in telegram.calls if method == "setMyCommands"]
            self.assertEqual(sorted(set(commands)), ["", "es", "ru", "zh"])
            chain.add("transfer", B, A, 7 * 10**12)
            self.assertTrue(wait(lambda: any("+7 MFC" in text for _, text in telegram.sent)))
        finally:
            first.kill()
            log = first.communicate()[1].decode()
        self.assertNotIn("Traceback", log)
        self.assertNotIn(TOKEN, log)

        chain.add("transfer", B, A, 8 * 10**12)  # пришло, пока бот был выключен
        second = subprocess.Popen(command, env=env, stderr=subprocess.PIPE)
        try:
            self.assertTrue(wait(lambda: any("+8 MFC" in text for _, text in telegram.sent)))
        finally:
            second.kill()
            second.communicate()
        self.assertEqual(sum("+7 MFC" in text for _, text in telegram.sent), 1)
        self.assertEqual(sum(method == "setMyProfilePhoto" for method, _ in telegram.calls), 1)


if __name__ == "__main__":
    unittest.main()
