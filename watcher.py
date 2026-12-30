"""Слежение за сетью MFCoin и вид уведомлений."""
import html
import logging
import re
import time

from mfc import ExplorerError, clean_name, event_time, format_units
from telegram import button, inline, link
from texts import t

log = logging.getLogger("bot")
REWARD_PERIOD = 3600        # сводка наград раз в час
TOKEN_NAME_WAIT = 600       # столько ждём, пока создатель токена впишет название
ASSET_ACCOUNTS_PER_ROUND = 15
BIG_PER_HOUR = 20           # больше крупных переводов за час в одну группу не пишем
BIG_MAX_AGE = 3 * 3600      # после долгого простоя старые крупные переводы в группу не пишем
LAG_BLOCKS, LATE_MINUTES = 100, 10  # с этого места считаем, что в сети сбой
ICONS = {"in": "📥", "out": "📤", "between": "🔁", "mint": "🪙", "burn": "🔥"}
SIGNS = {"in": "+", "out": "−", "between": "", "mint": "+", "burn": "−"}


def token_unit(symbol, asset_id):
    return f"<code>{html.escape(clean_name(symbol, 16) or f'#{asset_id}')}</code>"


def imitates_mfc(*names):
    flat = [re.sub(r"[^a-z0-9]", "", str(n or "").lower().replace("с", "c").replace("м", "m").replace("0", "o")) for n in names]
    return any(name in ("mfc", "mfcoin", "mfcoin2", "mfcoin2o") for name in flat)


class Notices:
    """Собирает текст и кнопки уведомления."""

    def __init__(self, web):
        self.web = web.rstrip("/")

    def _details(self, lang, event):
        tx = event.get("extrinsicHash")
        return link(t(lang, "b_explorer"), f"{self.web}/#/" + (f"tx/{tx}" if tx else f"block/{event['blockNumber']}"))

    def big(self, lang, event):
        return t(lang, "big", amount=format_units(event["amount"]), time=f"{event_time(event):%d.%m %H:%M}",
                 sender=html.escape(event.get("fromAddress") or "–"),
                 receiver=html.escape(event.get("toAddress") or "–")), inline(self._details(lang, event))

    def movement(self, event, mine, amount, unit, extra=(), kind="transfer"):
        """mine – кошельки одного чата, которых касается событие."""
        lang = mine[0]["lang"]
        by_account = {w["account"]: w for w in mine}
        sender, receiver = by_account.get(event.get("fromAccount")), by_account.get(event.get("toAccount"))
        title = kind if kind != "transfer" else "between" if sender and receiver else "in" if receiver else "out"
        labels = list(dict.fromkeys(html.escape(w["label"]) for w in (sender, receiver) if w))
        lines = [f"{ICONS[title]} <b>{SIGNS[title]}{amount} {unit}</b>", f"{t(lang, title)} · <b>{' → '.join(labels)}</b>"]
        other = {"in": ("from", "fromAddress"), "out": ("to", "toAddress")}.get(title)
        if other and event.get(other[1]):
            lines += ["", f"<blockquote>{t(lang, other[0])}\n<code>{html.escape(event[other[1]])}</code></blockquote>"]
        for line in extra:
            lines += ["", line]
        lines += ["", f"<i>{event_time(event):%d.%m %H:%M} UTC</i>"]
        wallet = receiver or sender
        return "\n".join(lines), inline([
            button(t(lang, "b_wallet"), f"o:{wallet['id']}", "primary"),
            self._details(lang, event)])


class Watcher:
    def __init__(self, storage, explorer, notices, clock=time.time):
        self.db, self.api, self.notices, self.clock = storage, explorer, notices, clock
        self._tokens_at = self._network_at = 0
        self._big = {}  # когда писали о крупных переводах в каждую группу

    def round(self):
        for step in (self.balances, self.assets, self.tokens, self.network, self.flush_rewards):
            try:
                step()
            except ExplorerError as error:
                log.warning("API MFCoin (%s): %s", step.__name__, error)

    @staticmethod
    def _by_chat(watchers, event_id, field):
        chats = {}
        for watch in watchers:
            if event_id > watch[field]:
                chats.setdefault(watch["chat_id"], []).append(watch)
        return chats.values()

    def balances(self):
        """Один общий поток событий на всех пользователей: нагрузка не растёт с их числом."""
        cursor = self.db.get("cursor")
        needed = self.db.one("SELECT 1 FROM watches UNION ALL SELECT 1 FROM chats WHERE big > 0 LIMIT 1")
        if cursor is None or not needed:
            self.db.set("cursor", self.api.newest_event_id())
            return
        more = True
        while more:
            events, more = self.api.events_after(cursor)
            if not events:
                return
            # Сообщения и позиция сохраняются вместе: при сбое ничего не теряется и не дублируется.
            with self.db.transaction():
                for event in events:
                    self._balance_event(event)
                cursor = int(events[-1]["id"])
                self.db.set("cursor", cursor)

    def _balance_event(self, event):
        kind = event["kind"]
        if kind not in ("transfer", "deposit"):
            return  # комиссии и технические записи
        if kind == "transfer":
            self._big_transfer(event)
        watchers = self.db.watchers({event.get("fromAccount"), event.get("toAccount")})
        for mine in self._by_chat(watchers, int(event["id"]), "start_id"):
            if kind == "transfer":
                outgoing = event.get("fromAccount") in {w["account"] for w in mine}
                if not outgoing and int(event["amount"]) < mine[0]["min_in"]:
                    continue
                amount = format_units(event["amount"])
                self.db.queue(mine[0]["chat_id"], *self.notices.movement(event, mine, amount, "MFC"))
            elif mine[0]["rewards"]:
                watch = self.db.one("SELECT * FROM watches WHERE id = ?", mine[0]["id"])
                self.db.run(
                    "UPDATE watches SET reward_sum = ?, reward_count = reward_count + 1, reward_since = ? WHERE id = ?",
                    str(int(watch["reward_sum"]) + int(event["amount"])),
                    watch["reward_since"] or self.clock(), watch["id"])

    def _big_transfer(self, event):
        now = self.clock()
        if now - event_time(event).timestamp() > BIG_MAX_AGE:
            return
        for chat in self.db.all("SELECT * FROM chats WHERE big > 0"):
            if int(event["amount"]) < chat["big"]:
                continue
            recent = [at for at in self._big.get(chat["chat_id"], []) if now - at < 3600]
            if len(recent) < BIG_PER_HOUR:
                recent.append(now)
                self.db.queue(chat["chat_id"], *self.notices.big(chat["lang"], event))
            self._big[chat["chat_id"]] = recent

    def network(self):
        """Сообщает о сбое один раз и ещё раз, когда он закончился."""
        if self.clock() - self._network_at < 60:
            return
        self._network_at = self.clock()
        best, finalized, _, updated = self.api.status()
        lag, minutes = best - finalized, int((self.clock() - updated) // 60)
        alarm = ("alarm_lag", lag) if lag > LAG_BLOCKS else ("alarm_late", minutes) if minutes >= LATE_MINUTES else None
        # Сбой и его конец считаются настоящими только после трёх проверок подряд.
        raised, streak = self.db.get("alarm") or 0, self.db.get("alarm_streak") or 0
        streak = streak + 1 if bool(alarm) != bool(raised) else 0
        with self.db.transaction():
            if streak >= 3:
                streak, raised = 0, int(bool(alarm))
                self.db.set("alarm", raised)
                for chat in self.db.all("SELECT * FROM chats WHERE net = 1"):
                    text = t(chat["lang"], alarm[0], n=alarm[1]) if alarm else t(chat["lang"], "alarm_over")
                    self.db.queue(chat["chat_id"], text)
            self.db.set("alarm_streak", streak)

    def flush_rewards(self):
        with self.db.transaction():
            ready = self.db.all(
                "SELECT w.*, c.lang FROM watches w JOIN chats c USING (chat_id) WHERE reward_since <= ?",
                self.clock() - REWARD_PERIOD)
            for watch in ready:
                self.db.queue(watch["chat_id"], t(
                    watch["lang"], "rewards", amount=format_units(watch["reward_sum"]),
                    label=html.escape(watch["label"]), count=watch["reward_count"]),
                    inline(button(t(watch["lang"], "b_wallet"), f"o:{watch['id']}", "primary")))
                self.db.run("UPDATE watches SET reward_sum='0', reward_count=0, reward_since=NULL WHERE id = ?", watch["id"])

    def assets(self):
        rows = self.db.all(
            "SELECT DISTINCT a.*, w.address FROM asset_cursors a JOIN watches w USING (account) "
            "ORDER BY checked LIMIT ?", ASSET_ACCOUNTS_PER_ROUND)
        for row in rows:
            try:
                events = self.api.asset_events(row["address"], row["cursor"])
            except ExplorerError as error:
                # Один сбойный кошелёк не должен задерживать остальные: он уйдёт в конец очереди.
                log.warning("API MFCoin (токены кошелька): %s", error)
                events = []
            with self.db.transaction():
                for event in events:
                    self._asset_event(event, row["account"])
                cursor = int(events[-1]["id"]) if events else row["cursor"]
                self.db.run("UPDATE asset_cursors SET cursor = ?, checked = ? WHERE account = ?",
                            cursor, self.clock(), row["account"])

    def _asset_event(self, event, account):
        kind = event["kind"]
        if kind not in ("transfer", "mint", "burn") or not event.get("amount"):
            return
        watchers = self.db.watchers({event.get("fromAccount"), event.get("toAccount")})
        for mine in self._by_chat(watchers, int(event["id"]), "asset_start_id"):
            accounts = {w["account"] for w in mine}
            # Перевод между своими кошельками виден в истории обоих: сообщаем один раз.
            if event.get("fromAccount") in accounts and account != event["fromAccount"]:
                continue
            if account not in accounts:
                continue
            lang, asset_id = mine[0]["lang"], event["assetId"]
            fake = imitates_mfc(event.get("assetName"), event.get("assetSymbol"))
            self.db.queue(mine[0]["chat_id"], *self.notices.movement(
                event, mine, format_units(event["amount"], event.get("assetDecimals") or 0),
                f"{token_unit(event.get('assetSymbol'), asset_id)} #{asset_id}",
                [t(lang, "fake")] if fake else [], kind))

    def tokens(self):
        if self.clock() - self._tokens_at < 60:
            return
        self._tokens_at = self.clock()
        tokens = {a["assetId"]: a for a in self.api.newest_tokens() if not a.get("destroyed")}
        last = self.db.get("last_token")
        newest = max(tokens, default=0)
        if last is None:
            self.db.set("last_token", newest)
            return
        with self.db.transaction():
            for asset_id in sorted(i for i in tokens if i > last):
                self.db.run("INSERT OR IGNORE INTO pending_tokens VALUES (?, ?)", asset_id, self.clock())
            self.db.set("last_token", max(last, newest))
            for row in self.db.all("SELECT * FROM pending_tokens ORDER BY asset_id"):
                asset = tokens.get(row["asset_id"])
                if asset and not asset.get("symbol") and self.clock() - row["seen"] < TOKEN_NAME_WAIT:
                    continue
                self.db.run("DELETE FROM pending_tokens WHERE asset_id = ?", row["asset_id"])
                if asset:
                    self._announce(asset)

    def _announce(self, asset):
        for chat in self.db.all("SELECT * FROM chats WHERE tokens = 1"):
            lang = chat["lang"]
            text = t(lang, "new_token", id=asset["assetId"],
                     name=html.escape(clean_name(asset.get("name")) or t(lang, "no_name")),
                     symbol=html.escape(clean_name(asset.get("symbol"), 16) or "–"),
                     supply=format_units(asset["supply"], asset["decimals"]))
            if imitates_mfc(asset.get("name"), asset.get("symbol")):
                text += "\n\n" + t(lang, "fake")
            self.db.queue(chat["chat_id"], text, inline(
                link(t(lang, "b_explorer"), f"{self.notices.web}/#/asset/{asset['assetId']}")))
