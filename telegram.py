"""Связь с Telegram и кнопки."""
import json
import secrets
import urllib.error
import urllib.request


class TelegramError(RuntimeError):
    def __init__(self, code, description, retry_after=0, new_chat_id=None):
        super().__init__(f"{code}: {description}")
        self.code, self.description, self.retry_after, self.new_chat_id = code, description, retry_after, new_chat_id


class Telegram:
    def __init__(self, token, base="https://api.telegram.org"):
        self._url = f"{base.rstrip('/')}/bot{token}/"

    def _request(self, method, data, content_type, timeout):
        request = urllib.request.Request(self._url + method, data=data, headers={"Content-Type": content_type})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read())["result"]
        except urllib.error.HTTPError as error:
            try:
                body = json.loads(error.read())
            except ValueError:
                body = {}
            extra = body.get("parameters", {})
            raise TelegramError(error.code, body.get("description", ""), extra.get("retry_after", 0),
                                extra.get("migrate_to_chat_id")) from None
        except (OSError, ValueError, KeyError) as error:
            # В тексте ошибки не должно быть адреса запроса: в нём токен.
            raise TelegramError(0, type(error).__name__) from None

    def call(self, method, http_timeout=15, **params):
        return self._request(method, json.dumps(params).encode(), "application/json", http_timeout)

    def send(self, chat_id, text, keyboard=None, topic=None):
        place = {"message_thread_id": topic} if topic else {}
        return self.call("sendMessage", chat_id=chat_id, text=text, **place, **self._look(keyboard))

    def edit(self, chat_id, message_id, text, keyboard=None):
        return self.call("editMessageText", chat_id=chat_id, message_id=message_id, text=text, **self._look(keyboard))

    @staticmethod
    def _look(keyboard):
        look = {"parse_mode": "HTML", "link_preview_options": {"is_disabled": True}}
        return {**look, "reply_markup": keyboard} if keyboard else look

    def _upload(self, method, name, kind, body, **fields):
        edge = secrets.token_hex(16)
        parts = b"".join(f'--{edge}\r\nContent-Disposition: form-data; name="{key}"\r\n\r\n{value}\r\n'.encode()
                         for key, value in fields.items())
        parts += (f'--{edge}\r\nContent-Disposition: form-data; name="{name}"; filename="{name}"\r\n'
                  f"Content-Type: {kind}\r\n\r\n").encode() + body + f"\r\n--{edge}--\r\n".encode()
        return self._request(method, parts, f"multipart/form-data; boundary={edge}", 30)

    def set_photo(self, jpeg):
        return self._upload("setMyProfilePhoto", "avatar", "image/jpeg", jpeg,
                            photo=json.dumps({"type": "static", "photo": "attach://avatar"}))

    def send_picture(self, chat_id, png, caption):
        return self._upload("sendPhoto", "photo", "image/png", png, chat_id=chat_id, caption=caption, parse_mode="HTML")


def button(text, data, style=None):
    """style: 'primary' – синяя, 'success' – зелёная, 'danger' – красная."""
    return {"text": text, "callback_data": data, **({"style": style} if style else {})}


def link(text, url):
    return {"text": text, "url": url}


def copy(text, value):
    return {"text": text, "copy_text": {"text": value}}


def inline(*rows):
    return {"inline_keyboard": [row if isinstance(row, list) else [row] for row in rows]}
