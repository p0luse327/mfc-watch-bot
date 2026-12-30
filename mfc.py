"""Всё, что касается сети MFCoin 2.0: адреса, суммы и чтение открытого API."""
import json
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

MFC_DECIMALS = 12
CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"
GENERATORS = (0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3)
BECH32M = 0x2BC830A3


class AddressError(ValueError):
    """Адрес неверный. code: 'testnet' или 'invalid'."""

    def __init__(self, code):
        super().__init__(code)
        self.code = code


class ExplorerError(RuntimeError):
    """API MFCoin не ответил или ответил непонятно."""


def _polymod(values):
    checksum = 1
    for value in values:
        top = checksum >> 25
        checksum = ((checksum & 0x1FFFFFF) << 5) ^ value
        for i, generator in enumerate(GENERATORS):
            if (top >> i) & 1:
                checksum ^= generator
    return checksum


def decode_address(address):
    """Проверяет контрольную сумму адреса mfcx1… и возвращает номер аккаунта 0x…"""
    hrp, _, encoded = address.rpartition("1")
    if hrp not in ("mfcx", "tmfcx") or len(encoded) != 59:
        raise AddressError("invalid")
    try:
        data = [CHARSET.index(char) for char in encoded]
    except ValueError:
        raise AddressError("invalid") from None
    expanded = [ord(c) >> 5 for c in hrp] + [0] + [ord(c) & 31 for c in hrp]
    if _polymod(expanded + data) != BECH32M:
        raise AddressError("invalid")
    accumulator = bits = 0
    payload = []
    for value in data[:-6]:
        accumulator = (accumulator << 5) | value
        bits += 5
        if bits >= 8:
            bits -= 8
            payload.append((accumulator >> bits) & 255)
            accumulator &= (1 << bits) - 1
    if bits >= 5 or accumulator or len(payload) != 33 or payload[0] != 0:
        raise AddressError("invalid")
    if hrp == "tmfcx":
        raise AddressError("testnet")
    return "0x" + bytes(payload[1:]).hex()


def format_units(raw, decimals=MFC_DECIMALS, places=6):
    """'1500000000000' -> '1.5'. Лишние знаки отбрасываются, не округляются."""
    whole, fraction = divmod(int(raw), 10 ** decimals)
    text = f"{whole:,}".replace(",", " ")
    digits = str(fraction).zfill(decimals) if decimals else ""
    # Совсем мелкие суммы показываем целиком, чтобы не вышел ноль.
    short = digits[:places].rstrip("0")
    if not short and whole == 0:
        short = digits.rstrip("0")
    return f"{text}.{short}" if short else text


def event_time(event):
    return datetime.fromisoformat(event["timestamp"].replace("Z", "+00:00"))


def clean_name(value, limit=32):
    """Имя токена может задать кто угодно: убираем невидимые и управляющие символы."""
    text = "".join(c for c in str(value or "") if unicodedata.category(c)[0] != "C")
    text = re.sub(r"\s+", " ", text).strip()
    return text[: limit - 1] + "…" if len(text) > limit else text


class Explorer:
    """Читает https://mf.life/api/mainnet-explorer. Ничего не отправляет в сеть."""

    PAGE = 50  # больше сервер за раз не отдаёт

    BURST = 12

    def __init__(self, base, per_second=2.5, timeout=12):
        """Лимит сервера – 180 запросов в минуту. Здесь выходит не больше 162."""
        self.base = base.rstrip("/")
        self.per_second = per_second
        self.timeout = timeout
        self._lock = threading.Lock()
        self._tokens, self._at = float(self.BURST), time.monotonic()

    def _wait_turn(self):
        with self._lock:
            now = time.monotonic()
            self._tokens = min(self.BURST, self._tokens + (now - self._at) * self.per_second)
            self._at = now
            self._tokens -= 1
            pause = max(0.0, -self._tokens / self.per_second)
        time.sleep(pause)

    def _get(self, path, **params):
        self._wait_turn()
        query = "?" + urllib.parse.urlencode(params) if params else ""
        request = urllib.request.Request(
            self.base + path + query,
            headers={"Accept": "application/json", "User-Agent": "mfc-watch-bot/2.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                result = json.loads(response.read())
        except urllib.error.HTTPError as error:
            raise ExplorerError(f"HTTP {error.code}") from None
        except (OSError, ValueError) as error:
            raise ExplorerError(type(error).__name__) from None
        if not isinstance(result, dict):
            raise ExplorerError("unexpected response")
        return result

    @staticmethod
    def _events(page, key):
        """События от старых к новым."""
        events = page.get(key)
        if not isinstance(events, list):
            raise ExplorerError(f"no {key}")
        try:
            return sorted(events, key=lambda event: int(event["id"]))
        except (KeyError, TypeError, ValueError):
            raise ExplorerError(f"bad {key}") from None

    def status(self):
        """(последний блок, подтверждённый блок, узлов на связи, время последнего обновления)"""
        status = self._get("/status")
        try:
            node = status["node"]
            return (int(node["bestNumber"]), int(node["finalizedNumber"]), int(str(node["peers"]), 0),
                    event_time({"timestamp": status["indexed"]["updatedAt"]}).timestamp())
        except (KeyError, TypeError, ValueError):
            raise ExplorerError("bad status") from None

    def newest_event_id(self):
        events = self._events(self._get("/activity", limit=1), "balanceEvents")
        return int(events[-1]["id"]) if events else 0

    def events_after(self, cursor):
        """(события новее cursor, есть ли ещё)."""
        page = self._get("/activity", after=cursor, limit=self.PAGE)
        events = [e for e in self._events(page, "balanceEvents") if int(e["id"]) > cursor]
        return events, bool(page.get("hasNewer")) and bool(events)

    def history(self, address, since, max_pages=40):
        """Операции MFC кошелька новее since (секунды). Второе значение – время, с которого список неполный, или None."""
        found, before = [], None
        for _ in range(max_pages):
            page = self._get(f"/accounts/{address}/activity", limit=self.PAGE, **({"before": before} if before else {}))
            events = self._events(page, "balanceEvents")[::-1]
            for event in events:
                if event_time(event).timestamp() < since:
                    return found, None
                found.append(event)
            if not events or not page.get("hasOlder"):
                return found, None
            before = events[-1]["id"]
        return found, event_time(found[-1])

    def account(self, address):
        page = self._get(f"/accounts/{address}", limit=20)
        if not isinstance(page.get("account"), dict):
            raise ExplorerError("no account")
        return page["account"], self._events(page, "balanceEvents")

    def account_assets(self, address):
        assets = self._get(f"/accounts/{address}/assets").get("assets")
        if not isinstance(assets, list):
            raise ExplorerError("no assets")
        return [a for a in assets if int(a.get("balance") or 0) > 0]

    def asset_events(self, address, cursor=None):
        params = {"limit": 30}
        if cursor:
            params["after"] = cursor
        page = self._get(f"/accounts/{address}/asset-activity", **params)
        return [e for e in self._events(page, "assetEvents") if int(e["id"]) > (cursor or 0)]

    def newest_tokens(self):
        assets = self._get("/assets", limit=30).get("assets")
        if not isinstance(assets, list):
            raise ExplorerError("no assets")
        return sorted(assets, key=lambda asset: asset["assetId"])
