"""PWA ikonlarını çalışma zamanında üreten küçük, bağımlılıksız çizici.

Depoda ikili (binary) dosya tutmamak için asit yeşili/obsidyen ikonlar
sunucu tarafında PNG olarak üretilir ve bellekte önbelleklenir.
"""
from __future__ import annotations

import math
import struct
import zlib
from functools import lru_cache

OBSIDIAN = (9, 9, 11)
ACID = (163, 230, 53)
INK = (244, 244, 245)

# dosya adı → (piksel boyutu, maskable mı)
SIZES: dict[str, tuple[int, bool]] = {
    "icon-192.png": (192, False),
    "icon-512.png": (512, False),
    "icon-maskable-512.png": (512, True),
    "apple-touch-icon.png": (180, False),
}


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return low if value < low else high if value > high else value


def _blend(canvas: bytearray, index: int, color: tuple[int, int, int], alpha: float) -> None:
    if alpha <= 0.0:
        return
    dest_alpha = canvas[index + 3] / 255.0
    out_alpha = alpha + dest_alpha * (1.0 - alpha)
    if out_alpha <= 0.0:
        return
    for channel in range(3):
        mixed = color[channel] * alpha + canvas[index + channel] * dest_alpha * (1.0 - alpha)
        canvas[index + channel] = int(mixed / out_alpha)
    canvas[index + 3] = int(out_alpha * 255)


def _rounded_background(canvas: bytearray, size: int, radius_ratio: float = 0.22) -> None:
    half = size / 2.0
    radius = size * radius_ratio
    inner = half - radius
    for y in range(size):
        py = y + 0.5 - half
        qy = abs(py) - inner
        for x in range(size):
            px = x + 0.5 - half
            qx = abs(px) - inner
            outside = math.hypot(max(qx, 0.0), max(qy, 0.0))
            distance = outside + min(max(qx, qy), 0.0) - radius
            coverage = _clamp(0.5 - distance)
            if coverage > 0:
                _blend(canvas, (y * size + x) * 4, OBSIDIAN, coverage)


def _glow(canvas: bytearray, size: int) -> None:
    center_x, center_y = size * 0.5, size * 0.44
    reach = size * 0.62
    for y in range(size):
        dy = y + 0.5 - center_y
        for x in range(size):
            index = (y * size + x) * 4
            if canvas[index + 3] == 0:
                continue
            strength = 1.0 - math.hypot(x + 0.5 - center_x, dy) / reach
            if strength > 0:
                _blend(canvas, index, ACID, 0.18 * strength * strength)


def _ellipse(canvas: bytearray, size: int, cx: float, cy: float, rx: float, ry: float, color) -> None:
    cx, cy, rx, ry = cx * size, cy * size, rx * size, ry * size
    scale = min(rx, ry)
    for y in range(max(0, int(cy - ry) - 2), min(size, int(cy + ry) + 3)):
        dy = y + 0.5 - cy
        for x in range(max(0, int(cx - rx) - 2), min(size, int(cx + rx) + 3)):
            dx = x + 0.5 - cx
            q = (dx / rx) ** 2 + (dy / ry) ** 2
            coverage = _clamp(0.5 + (1.0 - math.sqrt(q)) * scale)
            if coverage > 0:
                _blend(canvas, (y * size + x) * 4, color, coverage)


def _segment(canvas: bytearray, size: int, ax: float, ay: float, bx: float, by: float, width: float, color) -> None:
    ax, ay, bx, by, width = ax * size, ay * size, bx * size, by * size, width * size
    half = width / 2.0
    dx, dy = bx - ax, by - ay
    length_sq = dx * dx + dy * dy or 1.0
    for y in range(max(0, int(min(ay, by) - half) - 2), min(size, int(max(ay, by) + half) + 3)):
        for x in range(max(0, int(min(ax, bx) - half) - 2), min(size, int(max(ax, bx) + half) + 3)):
            px, py = x + 0.5, y + 0.5
            t = _clamp(((px - ax) * dx + (py - ay) * dy) / length_sq)
            dist = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            coverage = _clamp(0.5 + half - dist)
            if coverage > 0:
                _blend(canvas, (y * size + x) * 4, color, coverage)


def _render(size: int, maskable: bool) -> bytes:
    canvas = bytearray(size * size * 4)
    if maskable:
        # maskable: tam kare arka plan, içerik güvenli bölgede kalır
        _rounded_background(canvas, size, radius_ratio=0.0)
        scale = 0.78
    else:
        _rounded_background(canvas, size)
        scale = 1.0

    def point(x: float, y: float) -> tuple[float, float]:
        return 0.5 + (x - 0.5) * scale, 0.5 + (y - 0.5) * scale

    _glow(canvas, size)

    # bacaklar
    for ax, ay, bx, by in (
        (0.318, 0.50, 0.145, 0.395),
        (0.305, 0.615, 0.115, 0.625),
        (0.320, 0.725, 0.155, 0.845),
        (0.682, 0.50, 0.855, 0.395),
        (0.695, 0.615, 0.885, 0.625),
        (0.680, 0.725, 0.845, 0.845),
    ):
        _segment(canvas, size, *point(ax, ay), *point(bx, by), 0.042 * 1.0 if not maskable else 0.042, ACID)

    # antenler
    for ax, ay, bx, by in ((0.452, 0.28, 0.335, 0.095), (0.548, 0.28, 0.665, 0.095)):
        _segment(canvas, size, *point(ax, ay), *point(bx, by), 0.046, ACID)

    # gövde + baş
    bx, by = point(0.5, 0.615)
    rx, ry = 0.205 * scale, 0.225 * scale
    _ellipse(canvas, size, bx, by, rx, ry, ACID)
    hx, hy = point(0.5, 0.345)
    _ellipse(canvas, size, hx, hy, 0.118 * scale, 0.118 * scale, ACID)

    # kanat ayrım çizgisi
    _segment(canvas, size, *point(0.5, 0.45), *point(0.5, 0.82), 0.012 * scale, OBSIDIAN)

    # gözler + parlama
    for ex in (0.445, 0.555):
        px, py = point(ex, 0.335)
        _ellipse(canvas, size, px, py, 0.032 * scale, 0.032 * scale, OBSIDIAN)
    for ex in (0.452, 0.562):
        px, py = point(ex, 0.325)
        _ellipse(canvas, size, px, py, 0.010 * scale, 0.010 * scale, INK)

    return bytes(canvas)


def _png(rgba: bytes, size: int) -> bytes:
    raw = bytearray()
    stride = size * 4
    for y in range(size):
        raw.append(0)
        raw.extend(rgba[y * stride : (y + 1) * stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    header = struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )


@lru_cache(maxsize=8)
def icon_png(filename: str) -> bytes | None:
    """Dosya adına göre PNG baytları (bellekte önbelleklenir)."""
    spec = SIZES.get(filename)
    if not spec:
        return None
    size, maskable = spec
    return _png(_render(size, maskable), size)
