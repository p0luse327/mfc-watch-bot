"""Картинка с QR-кодом для получения MFC. Рисуется без сторонних библиотек.

Фон и буквы лежат в card.png, поверх кладутся QR-код и адрес.
В QR записан только адрес, как в официальном MFCoin Wallet.
"""
import struct
import zlib
from functools import lru_cache
from pathlib import Path

TEMPLATE = Path(__file__).resolve().parent / "card.png"
WIDTH, HEIGHT = 720, 1000          # сама карточка; ниже в файле лежит ряд букв
SIZE, MODULE = 37, 12              # QR версии 5: 37 на 37 клеток
QR_X, QR_Y = (WIDTH - SIZE * MODULE) // 2, 214
LETTERS = "qpzry9x8gf2tvdw0s3jn54khce6mua7l1"
CELL_W, CELL_H, PER_ROW = 26, 40, 17
TEXT_X, TEXT_Y = (WIDTH - 16 * CELL_W) // 2, 698
DARK = bytes((24, 16, 62))
DATA, CHECK = 43, 24               # байтов данных и проверки в каждом из двух блоков (уровень M)


def _gf_tables():
    exp, log, value = [0] * 512, [0] * 256, 1
    for i in range(255):
        exp[i], log[value] = value, i
        value = (value << 1) ^ (0x11D if value & 128 else 0)
    exp[255:510] = exp[:255]
    return exp, log


EXP, LOG = _gf_tables()


def _check_bytes(data):
    generator = [1]
    for i in range(CHECK):
        generator = [(a and EXP[LOG[a] + i]) ^ b for a, b in zip(generator + [0], [0] + generator)]
        # множители идут от старшей степени к младшей
    generator = generator[::-1]
    rest = list(data) + [0] * CHECK
    for i in range(len(data)):
        if rest[i]:
            shift = LOG[rest[i]]
            for j, g in enumerate(generator):
                if g:
                    rest[i + j] ^= EXP[LOG[g] + shift]
    return rest[-CHECK:]


def qr_matrix(text):
    """Матрица QR-кода (True – тёмная клетка) для строки до 84 байт."""
    raw = text.encode("ascii")
    if len(raw) > 84:
        raise ValueError("too long")
    bits = f"0100{len(raw):08b}" + "".join(f"{b:08b}" for b in raw) + "0000"
    data = [int(bits[i:i + 8].ljust(8, "0"), 2) for i in range(0, len(bits), 8)]
    data += [(0xEC, 0x11)[i % 2] for i in range(2 * DATA - len(data))]
    blocks = [data[:DATA], data[DATA:]]
    checks = [_check_bytes(block) for block in blocks]
    stream = [b for pair in zip(*blocks) for b in pair] + [b for pair in zip(*checks) for b in pair]

    grid = [[None] * SIZE for _ in range(SIZE)]
    for row, col in ((0, 0), (0, SIZE - 7), (SIZE - 7, 0)):          # три больших квадрата по углам
        for r in range(-1, 8):
            for c in range(-1, 8):
                if 0 <= row + r < SIZE and 0 <= col + c < SIZE:
                    ring = max(abs(r - 3), abs(c - 3))
                    grid[row + r][col + c] = ring in (0, 1, 3)
    for r in range(-2, 3):                                           # малый квадрат
        for c in range(-2, 3):
            grid[30 + r][30 + c] = max(abs(r), abs(c)) != 1
    for i in range(8, SIZE - 8):
        grid[6][i] = grid[i][6] = i % 2 == 0
    grid[SIZE - 8][8] = True
    form = ([(8, i) for i in (0, 1, 2, 3, 4, 5, 7, 8)] + [(i, 8) for i in (7, 5, 4, 3, 2, 1, 0)],
            [(SIZE - 1 - i, 8) for i in range(7)] + [(8, SIZE - 8 + i) for i in range(8)])
    for row, col in form[0] + form[1]:
        grid[row][col] = False

    free, col, up = [], SIZE - 1, True
    while col > 0:
        if col == 6:
            col -= 1
        for row in (range(SIZE - 1, -1, -1) if up else range(SIZE)):
            free += [(row, c) for c in (col, col - 1) if grid[row][c] is None]
        col, up = col - 2, not up
    flow = "".join(f"{b:08b}" for b in stream).ljust(len(free), "0")

    masks = (lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0,
             lambda r, c: (r + c) % 3 == 0, lambda r, c: (r // 2 + c // 3) % 2 == 0,
             lambda r, c: r * c % 2 + r * c % 3 == 0, lambda r, c: (r * c % 2 + r * c % 3) % 2 == 0,
             lambda r, c: ((r + c) % 2 + r * c % 3) % 2 == 0)
    best = None
    for number, mask in enumerate(masks):
        result = [list(line) for line in grid]
        for (row, col), bit in zip(free, flow):
            result[row][col] = (bit == "1") != mask(row, col)
        code = number << 10                                          # уровень M обозначается нулями
        for i in range(4, -1, -1):
            if code >> (i + 10) & 1:
                code ^= 0x537 << i
        code = ((number << 10) | code) ^ 0x5412
        for places in form:
            for i, (row, col) in enumerate(places):
                result[row][col] = bool(code >> (14 - i) & 1)
        score = _penalty(result)
        if best is None or score < best[0]:
            best = score, result
    return best[1]


def _penalty(grid):
    """Чем меньше одноцветных полос и пятен, тем легче камере прочитать код."""
    score = 0
    for lines in (grid, zip(*grid)):
        for line in lines:
            run, last = 0, None
            for cell in line:
                run = run + 1 if cell == last else 1
                last = cell
                score += 3 if run == 5 else 1 if run > 5 else 0
    for r in range(SIZE - 1):
        for c in range(SIZE - 1):
            score += 3 * (grid[r][c] == grid[r][c + 1] == grid[r + 1][c] == grid[r + 1][c + 1])
    return score


@lru_cache(1)
def _template():
    raw = TEMPLATE.read_bytes()
    width, height = struct.unpack(">II", raw[16:24])
    pixels, at = b"", 8
    while at < len(raw):
        length, kind = struct.unpack(">I4s", raw[at:at + 8])
        if kind == b"IDAT":
            pixels += raw[at + 8:at + 8 + length]
        at += length + 12
    lines, stride = zlib.decompress(pixels), width * 3 + 1
    return [lines[y * stride + 1:(y + 1) * stride] for y in range(height)]


def png(rows, width):
    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))
    header = struct.pack(">IIBBBBB", width, len(rows), 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(b"".join(b"\0" + bytes(row) for row in rows), 6)) + chunk(b"IEND", b""))


def receive_card(address):
    template = _template()
    rows = [bytearray(line) for line in template[:HEIGHT]]
    for r, line in enumerate(qr_matrix(address)):
        for c, dark in enumerate(line):
            if dark:
                start = (QR_X + c * MODULE) * 3
                for y in range(QR_Y + r * MODULE, QR_Y + (r + 1) * MODULE):
                    rows[y][start:start + MODULE * 3] = DARK * MODULE
    for i, letter in enumerate(address):
        index = LETTERS.index(letter)
        from_x, from_y = index % PER_ROW * CELL_W * 3, HEIGHT + index // PER_ROW * CELL_H
        to_x, to_y = (TEXT_X + i % 16 * CELL_W) * 3, TEXT_Y + i // 16 * CELL_H
        for y in range(CELL_H):
            rows[to_y + y][to_x:to_x + CELL_W * 3] = template[from_y + y][from_x:from_x + CELL_W * 3]
    return png(rows, WIDTH)
