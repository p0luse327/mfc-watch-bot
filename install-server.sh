#!/bin/bash
# Ставит бота на сервер Ubuntu или Debian. Повторный запуск обновляет бота, кошельки на сервере сохраняются.
set -euo pipefail
FROM="$(cd "$(dirname "$0")" && pwd)"
APP=/opt/mfc-watch-bot
DATA=/var/lib/mfc-watch-bot

fail() { echo; echo "ОШИБКА: $1"; exit 1; }
[ "$(id -u)" = 0 ] || fail "нужны права root. Запустите: sudo bash install-server.sh"
command -v systemctl >/dev/null || fail "на этом сервере нет systemd. Возьмите Ubuntu 24.04."

if ! command -v python3 >/dev/null; then
  echo "Ставлю Python..."
  apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq python3 >/dev/null
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || fail "нужен Python 3.10 или новее. Возьмите Ubuntu 24.04."

if [ ! -f "$FROM/config.txt" ] && [ -f "$APP/config.txt" ]; then cp "$APP/config.txt" "$FROM/config.txt"; fi
grep -Eq '^BOT_TOKEN=.{30,}' "$FROM/config.txt" 2>/dev/null \
  || fail "нет токена в config.txt. Сначала запустите бота на своём компьютере и вставьте токен."

systemctl stop mfc-watch-bot 2>/dev/null || true
id mfcbot >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin mfcbot

install -d -m 755 "$APP"
cp "$FROM"/*.py "$FROM"/*.jpg "$FROM"/*.png "$APP/"
install -m 640 -o root -g mfcbot "$FROM/config.txt" "$APP/config.txt"

install -d -m 750 -o mfcbot -g mfcbot "$DATA"
if [ ! -f "$DATA/bot.db" ] && [ -f "$FROM/bot.db" ]; then
  echo "Переношу кошельки и настройки..."
  cp "$FROM"/bot.db* "$DATA/"
fi
chown -R mfcbot:mfcbot "$DATA"

cat > /etc/systemd/system/mfc-watch-bot.service <<UNIT
[Unit]
Description=MFC Watch Telegram bot
Wants=network-online.target
After=network-online.target

[Service]
User=mfcbot
WorkingDirectory=$APP
ExecStart=/usr/bin/env python3 bot.py
Environment=DB_PATH=$DATA/bot.db PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
Restart=always
RestartSec=10
NoNewPrivileges=yes
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
ReadWritePaths=$DATA

[Install]
WantedBy=multi-user.target
UNIT

STARTED="$(date '+%Y-%m-%d %H:%M:%S')"
systemctl daemon-reload
systemctl enable --quiet mfc-watch-bot
systemctl start mfc-watch-bot
echo "Проверяю, что бот запустился..."
for _ in $(seq 30); do
  sleep 1
  LOG="$(journalctl -u mfc-watch-bot --since "$STARTED" --no-pager -o cat 2>/dev/null || true)"
  if grep -q "Бот работает" <<<"$LOG"; then
    echo "$LOG" | grep -E '^\[' || true
    echo
    echo "ГОТОВО. Бот работает на сервере и сам включится после перезагрузки."
    exit 0
  fi
done
echo "$LOG" | tail -15
fail "бот не запустился. Пришлите текст выше тому, кто помогает (токена в нём нет)."
