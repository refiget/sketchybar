import os
import struct
import zlib
from pathlib import Path


HEIGHT = 32
WING = 74
ICONS = Path(__file__).resolve().parents[1] / "icons/highlighter"
CACHE = Path.home() / "Library/Caches/sketchybar/highlighter"

FOCUS_STATE = CACHE.parent / "do-not-disturb.state"


def do_not_disturb():
    try:
        return FOCUS_STATE.read_text().strip() == "on"
    except FileNotFoundError:
        return False


def pen_art(name, focused):
    return ICONS / (f"{name}-focus.png" if focused else f"{name}.png")


def focus_color(color):
    red, green, blue, alpha = color
    return bytes((max(0, red - 15), max(0, green - 39), min(255, blue + 117), alpha))


LEADING_EDGE = (13, 5) + (3,) * 5 + (2,) * 12
MARKER_FILL = bytes((226, 230, 117, 239))
INK = ((bytes((218, 224, 110, 234)),) + (MARKER_FILL,) * 14
       + (bytes((213, 222, 106, 237)),) * 3 + (bytes((201, 212, 100, 225)),))


def write_png(target, width, height, pixels):
    def chunk(kind, payload):
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload))

    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    content = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
    content += chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")
    pending = target.with_suffix(f".{os.getpid()}.tmp")
    pending.write_bytes(content)
    pending.replace(target)
    return target


def stroke(width, height, focused=False):
    variant = "-focus" if focused else ""
    target = CACHE / f"stroke{variant}-{width}x{height}.png"
    if target.exists() and target.stat().st_mtime_ns >= Path(__file__).stat().st_mtime_ns:
        return target
    CACHE.mkdir(parents=True, exist_ok=True)

    # The last column meets the wet face of the nib. Only the start of the stroke feathers.
    w, h = 2 * width, 2 * height
    rows = [bytes(1 + 4 * w)] * HEIGHT
    ink = tuple(map(focus_color, INK)) if focused else INK
    for y, (inset, color) in enumerate(zip(LEADING_EDGE, ink), start=6):
        edge = min(w, round(inset * h / HEIGHT))
        rows[y] = b"\0" + bytes(4 * edge) + color * (w - edge)
    pixels = b"".join(rows[y * HEIGHT // h] for y in range(h))
    return write_png(target, w, h, pixels)


def folio(width, height, paper_edge):
    target = CACHE / f"folio-{width}x{height}-{paper_edge}.png"
    if target.exists() and target.stat().st_mtime_ns >= Path(__file__).stat().st_mtime_ns:
        return target
    CACHE.mkdir(parents=True, exist_ok=True)
    ink, paper, grid = bytes.fromhex("292d25ff"), bytes.fromhex("eae7cfff"), bytes.fromhex("c9cbb5ff")
    grid_row = (grid + paper * 6) * ((width + 6) // 7)
    rows = []
    for y in range(height):
        row = bytearray(width * 4)
        yy = y * 32 / height
        if 1 <= yy < 31:
            inset = int(max(0, 5 - yy, yy - 27))
            end = width - int(max(0, 8 - yy, yy - 27))
            row[inset*4:end*4] = ink * (end - inset)
            if 3 <= yy < 29:
                tail = max(inset + 2, min(end - 2, paper_edge + round((HEIGHT / 2 - yy) / 2)))
                start = inset + 2
                if (int(yy) - 5) % 7 == 0:
                    row[start*4:tail*4] = grid * (tail-start)
                else:
                    row[start*4:tail*4] = grid_row[start*4:tail*4]
        rows.append(b"\0" + row)
    return write_png(target, width, height, b"".join(rows))


def space_tab(width, active, first, last, dark_fill=None):
    target = CACHE / f"{dark_fill + '-' if dark_fill else ''}tab-{width}-{int(active)}-{int(first)}-{int(last)}.png"
    if target.exists() and target.stat().st_mtime_ns >= Path(__file__).stat().st_mtime_ns:
        return target
    CACHE.mkdir(parents=True, exist_ok=True)
    fill = MARKER_FILL if active else bytes.fromhex("d3d2bbff")
    edge = bytes.fromhex("292d25ff" if active else "a6a790ff")
    if dark_fill:
        fill, edge = bytes.fromhex(dark_fill + "ff"), bytes.fromhex("151910ff")
    rows = []
    for y in range(HEIGHT):
        row = bytearray(4 * width)
        if 3 <= y <= 27:
            left = max(0, 7-y) if first else 0
            right = width - max(0, 9-y) if last else width
            row[left*4:right*4] = fill * (right-left)
            if last:
                row[(right-1)*4:right*4] = edge
            if y >= (25 if active else 27):
                row[left*4:right*4] = edge * (right-left)
        rows.append(b"\0" + row)
    return write_png(target, width, HEIGHT, b"".join(rows))
