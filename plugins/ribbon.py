import struct
import zlib
from pathlib import Path


def ribbon(width, height):
    path = Path.home() / f"Library/Caches/sketchybar/projector-beam-{width}x{height}.png"
    if path.exists():
        return path

    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))

    # Match the three horizontal bands at the outer edge of the lens sprite.
    top = round(4 * height / 32)
    border = max(1, round(height / 32))
    empty = b"\0" + bytes(4 * width)
    rim = b"\0" + bytes.fromhex("d5b278ff") * width
    light = b"\0" + bytes.fromhex("efdbadff") * width
    rows = empty * top + rim * border + light * (height - 2 * (top + border)) + rim * border + empty * top
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))
    return path
