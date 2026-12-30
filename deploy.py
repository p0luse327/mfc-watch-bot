"""Окно для переноса бота на сервер. Пароль нигде не сохраняется."""
import io
import queue
import re
import subprocess
import sys
import tarfile
import threading
from pathlib import Path

HERE = Path(__file__).resolve().parent
CONFIG = HERE / "config.txt"
SERVER = HERE / "server.txt"
TOKEN = re.compile(r"\d+:[\w-]{30,}")
REMOTE = "D=$(mktemp -d) && tar -xzf - --no-same-owner -C $D && bash $D/install-server.sh 2>&1"


def saved_token():
    if CONFIG.exists():
        for line in CONFIG.read_text(encoding="utf-8-sig").splitlines():
            if line.startswith("BOT_TOKEN=") and TOKEN.fullmatch(line[10:].strip()):
                return line[10:].strip()
    return ""


def save_token(token):
    lines = CONFIG.read_text(encoding="utf-8-sig").splitlines() if CONFIG.exists() else ["POLL_SECONDS=10"]
    lines = [line for line in lines if not line.startswith("BOT_TOKEN=")]
    CONFIG.write_text("\n".join([*lines, f"BOT_TOKEN={token}", ""]), encoding="utf-8")


def pack():
    """Файлы бота вместе с токеном и кошельками."""
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for file in sorted(HERE.iterdir()):
            wanted = file.suffix in (".py", ".jpg", ".png", ".sh") or file.name == "config.txt" or file.name.startswith("bot.db")
            if file.is_file() and wanted:
                archive.add(file, file.name)
    return buffer.getvalue()


def ssh_library(say):
    try:
        import paramiko
    except ImportError:
        say("Готовлю программу, это один раз. Подождите до минуты...")
        result = subprocess.run([sys.executable, "-m", "pip", "install", "--quiet", "--disable-pip-version-check", "paramiko"],
                                capture_output=True, text=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        if result.returncode:
            raise RuntimeError("Не удалось скачать нужную библиотеку. Проверьте интернет.\n" + result.stderr[-400:]) from None
        import importlib
        import site
        importlib.invalidate_caches()
        if site.getusersitepackages() not in sys.path:
            sys.path.append(site.getusersitepackages())
        import paramiko
    return paramiko


def deploy(address, password, say, port=22):
    """Отправляет бота на сервер и запускает установку. True – бот заработал."""
    paramiko = ssh_library(say)
    say(f"Подключаюсь к {address}...")
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        client.connect(address, port=port, username="root", password=password, timeout=20, banner_timeout=30, auth_timeout=30,
                       allow_agent=False, look_for_keys=False)
        say("Пароль подошёл. Отправляю бота...")
        channel = client.get_transport().open_session()
        channel.exec_command(REMOTE)
        channel.sendall(pack())
        channel.shutdown_write()
        with channel.makefile("rb") as output:
            for line in output:
                say(line.decode("utf-8", "replace").rstrip())
        return channel.recv_exit_status() == 0
    except paramiko.BadAuthenticationType:
        say("ОШИБКА: этот сервер не пускает по паролю. Напишите об этом Claude.")
    except paramiko.AuthenticationException:
        say("ОШИБКА: пароль не подошёл. Скопируйте его на странице сервера ещё раз.")
    except (OSError, EOFError, paramiko.SSHException) as error:
        say(f"ОШИБКА: нет связи с сервером ({type(error).__name__}). Проверьте адрес и что сервер включён.")
    finally:
        client.close()
    return False


class Window:
    def __init__(self, tk):
        self.tk, self.messages = tk, queue.Queue()
        self.root = root = tk.Tk()
        root.title("MFC Watch: перенос на сервер")
        root.configure(padx=22, pady=18)
        big, normal = ("Segoe UI", 15, "bold"), ("Segoe UI", 11)
        tk.Label(root, text="Перенос бота на сервер", font=big).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        tk.Label(root, text="Сначала закройте чёрное окно, где работает бот.", font=normal, fg="#666").grid(
            row=1, column=0, columnspan=3, sticky="w", pady=(0, 12))
        self.token = tk.StringVar(value=saved_token())
        self.address = tk.StringVar(value=SERVER.read_text().strip() if SERVER.exists() else "")
        self.password, self.shown = tk.StringVar(), tk.BooleanVar()
        self.row = 2
        if not self.token.get():
            self._field("Токен бота из @BotFather", self.token, normal, hidden=True)
        self._field("Адрес сервера", self.address, normal)
        self.secret = self._field("Пароль сервера", self.password, normal, hidden=True)
        tk.Checkbutton(root, text="Показать пароль", variable=self.shown, font=normal,
                       command=lambda: self.secret.config(show="" if self.shown.get() else "●")).grid(row=self.row, column=1, sticky="w")
        self.start = tk.Button(root, text="Перенести бота", font=("Segoe UI", 12, "bold"), bg="#2fa85a", fg="white",
                               activebackground="#278f4c", activeforeground="white", padx=18, pady=7, command=self.run)
        self.start.grid(row=self.row + 1, column=0, columnspan=3, pady=14)
        self.log = tk.Text(root, height=13, width=74, font=("Consolas", 10), state="disabled", bg="#f4f4f6", relief="flat", padx=8, pady=8)
        self.log.grid(row=self.row + 2, column=0, columnspan=3)
        self.secret.focus_set()
        root.after(100, self._drain)

    def _field(self, title, variable, font, hidden=False):
        tk = self.tk
        tk.Label(self.root, text=title, font=font).grid(row=self.row, column=0, sticky="w", pady=5, padx=(0, 12))
        entry = tk.Entry(self.root, textvariable=variable, font=font, width=38, show="●" if hidden else "")
        entry.grid(row=self.row, column=1, sticky="we")
        entry.bind("<Control-KeyPress>", lambda event: self._russian_paste(event, variable))
        tk.Button(self.root, text="Вставить", font=font, command=lambda: self._paste(variable)).grid(row=self.row, column=2, padx=(8, 0))
        self.row += 1
        return entry

    def _paste(self, variable):
        try:
            variable.set(self.root.clipboard_get().strip())
        except self.tk.TclError:
            self._say("Буфер пуст: сначала скопируйте текст.")

    def _russian_paste(self, event, variable):
        """При русской раскладке обычный Ctrl+V в таких окнах не срабатывает."""
        if event.keycode == 86 and event.keysym.lower() != "v":
            self._paste(variable)
            return "break"
        return None

    def _say(self, text):
        self.messages.put(text)

    def _drain(self):
        while not self.messages.empty():
            message = self.messages.get()
            if message is True or message is False:
                self.start.config(state="normal", text="Перенести бота")
                message = ("\nВсё получилось! Бот работает на сервере, это окно можно закрыть.\n"
                           "start-windows.bat больше не открывайте: должна работать одна копия."
                           if message else "\nНе получилось. Пришлите Claude снимок этого окна.")
                self.shown.set(False)
                self.secret.config(show="●")
            self.log.config(state="normal")
            self.log.insert("end", message + "\n")
            self.log.see("end")
            self.log.config(state="disabled")
        self.root.after(100, self._drain)

    def run(self):
        token, address, password = self.token.get().strip(), self.address.get().strip(), self.password.get().strip()
        if not TOKEN.fullmatch(token):
            self._say("Токен пустой или скопирован не полностью. Он выглядит так: 123456789:ABC...")
        elif not re.fullmatch(r"[\w.:-]+", address):
            self._say("Впишите адрес сервера: четыре числа через точку.")
        elif not password:
            self._say("Впишите пароль сервера.")
        else:
            save_token(token)
            self.start.config(state="disabled", text="Подождите...")
            threading.Thread(target=self._work, args=(address, password), daemon=True).start()

    def _work(self, address, password):
        done = False
        try:
            done = deploy(address, password, self._say)
        except Exception as error:
            self._say(f"ОШИБКА: {error}")
        self.messages.put(done)


def main():
    try:
        import tkinter
    except ImportError:
        sys.exit("В этом Python нет окон (tkinter). Установите Python с python.org.")
    Window(tkinter).root.mainloop()


if __name__ == "__main__":
    main()
