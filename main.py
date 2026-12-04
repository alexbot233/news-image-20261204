#!/usr/bin/env python3
"""Draw the 4 December 2026 world-news front page as a single PNG.

Standard library only. The image is generated deterministically, so two runs
produce byte-identical files.
"""

import math
import os
import struct
import zlib

WIDTH = 1024
HEIGHT = 1024

# Paper, ink and the shared page palette.
PAPER = (242, 238, 228)
CARD = (255, 253, 247)
INK = (19, 35, 58)
MUTED = (76, 88, 102)
SHADOW = (214, 207, 193)
NAVY = (11, 31, 51)
RED = (181, 18, 43)
GOLD = (214, 171, 78)
CREAM = (255, 246, 227)
WHITE = (255, 255, 255)

# Region colours. Each story card takes its header colour from its region.
REGION = {
    "AFRICA": {"accent": (176, 84, 24), "tint": (250, 238, 224)},
    "ASIA": {"accent": (161, 29, 53), "tint": (250, 232, 236)},
    "AMERICAS": {"accent": (29, 78, 137), "tint": (232, 240, 250)},
    "EUROPE": {"accent": (35, 98, 74), "tint": (231, 243, 236)},
    "MIDDLE EAST": {"accent": (99, 56, 154), "tint": (241, 235, 249)},
    "WORLD": {"accent": (21, 82, 120), "tint": (231, 241, 246)},
}


# ---------------------------------------------------------------------------
# 5 by 7 bitmap font
# ---------------------------------------------------------------------------

GLYPHS = {
    "A": (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "B": ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    "C": (".###.", "#...#", "#....", "#....", "#....", "#...#", ".###."),
    "D": ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    "E": ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    "F": ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    "G": (".###.", "#...#", "#....", "#.###", "#...#", "#...#", ".###."),
    "H": ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    "I": (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "J": ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    "K": ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    "L": ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    "M": ("#...#", "##.##", "#.#.#", "#...#", "#...#", "#...#", "#...#"),
    "N": ("#...#", "##..#", "#.#.#", "#..##", "#...#", "#...#", "#...#"),
    "O": (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "P": ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    "Q": (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    "R": ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    "S": (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    "T": ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    "U": ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    "V": ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    "W": ("#...#", "#...#", "#...#", "#...#", "#.#.#", "##.##", "#...#"),
    "X": ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    "Y": ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    "Z": ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    "0": (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    "1": ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    "2": (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    "3": ("#####", "...#.", "..#..", "...#.", "....#", "#...#", ".###."),
    "4": ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    "5": ("#####", "#....", "#....", "####.", "....#", "#...#", ".###."),
    "6": ("..##.", ".#...", "#....", "####.", "#...#", "#...#", ".###."),
    "7": ("#####", "....#", "...#.", "..#..", ".#...", ".#...", ".#..."),
    "8": (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    "9": (".###.", "#...#", "#...#", ".####", "....#", "...#.", ".##.."),
    " ": (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    ".": (".....", ".....", ".....", ".....", ".....", ".....", "..#.."),
    ",": (".....", ".....", ".....", ".....", ".....", "..#..", ".#..."),
    ":": (".....", "..#..", ".....", ".....", ".....", "..#..", "....."),
    "-": (".....", ".....", ".....", "#####", ".....", ".....", "....."),
    "/": ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    "?": (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "!": ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    "%": ("#...#", "#..#.", "...#.", "..#..", ".#...", ".#..#", "#...#"),
    "+": (".....", "..#..", "..#..", "#####", "..#..", "..#..", "....."),
    "'": ("..#..", "..#..", ".....", ".....", ".....", ".....", "....."),
}


def text_width(text, scale, spacing=1):
    """Width in pixels of a rendered string."""
    if not text:
        return 0
    return len(text) * (5 + spacing) * scale - spacing * scale


def draw_text(canvas, x, y, text, colour, scale=2, max_width=None, max_height=None):
    """Draw uppercase bitmap text and return its pixel width.

    Supplying max_width/max_height turns clipping into an explicit error, so a
    too-long line can never quietly leave the card it belongs to.
    """
    text = text.upper()
    width = text_width(text, scale)
    height = 7 * scale
    if max_width is not None and width > max_width:
        raise ValueError("text too wide for its box: %r (%d > %d)" % (text, width, max_width))
    if max_height is not None and height > max_height:
        raise ValueError("text too tall for its box: %r (%d > %d)" % (text, height, max_height))
    cursor = x
    for char in text:
        glyph = GLYPHS.get(char, GLYPHS["?"])
        for row_index, row in enumerate(glyph):
            for col_index, pixel in enumerate(row):
                if pixel == "#":
                    canvas.rect(cursor + col_index * scale, y + row_index * scale, scale, scale, colour)
        cursor += 6 * scale
    return width


def draw_text_centred(canvas, centre_x, y, text, colour, scale=2, max_width=None):
    width = text_width(text.upper(), scale)
    draw_text(canvas, centre_x - width // 2, y, text, colour, scale, max_width=max_width)
    return width


def wrap_text(text, scale, max_width):
    """Wrap uppercase text on word boundaries, returning the lines to draw.

    Words that are individually wider than the box are broken between glyphs,
    so a headline can never be quietly clipped by a card edge.
    """
    words = text.upper().split()
    lines = []
    current = ""
    for word in words:
        candidate = word if not current else current + " " + word
        if text_width(candidate, scale) <= max_width:
            current = candidate
            continue
        if current:
            lines.append(current)
        if text_width(word, scale) <= max_width:
            current = word
            continue
        piece = ""
        for char in word:
            candidate = piece + char
            if piece and text_width(candidate, scale) > max_width:
                lines.append(piece)
                piece = char
            else:
                piece = candidate
        current = piece
    if current:
        lines.append(current)
    return lines


# ---------------------------------------------------------------------------
# Canvas and PNG writer
# ---------------------------------------------------------------------------

class Canvas:
    def __init__(self, width, height, background):
        self.width = width
        self.height = height
        self.data = bytearray(bytes(background) * (width * height))

    def rect(self, x, y, width, height, colour):
        x = int(round(x))
        y = int(round(y))
        width = int(round(width))
        height = int(round(height))
        if width <= 0 or height <= 0:
            return
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.width, x + width)
        y1 = min(self.height, y + height)
        if x0 >= x1 or y0 >= y1:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            start = (yy * self.width + x0) * 3
            self.data[start:start + len(row)] = row

    def polygon(self, points, colour):
        if len(points) < 3:
            return
        ys = [p[1] for p in points]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.height - 1, int(math.ceil(max(ys))))
        count = len(points)
        for y in range(y0, y1 + 1):
            scan = y + 0.5
            hits = []
            for index in range(count):
                x1, y1p = points[index]
                x2, y2p = points[(index + 1) % count]
                if y1p == y2p:
                    continue
                if (y1p <= scan < y2p) or (y2p <= scan < y1p):
                    t = (scan - y1p) / (y2p - y1p)
                    hits.append(x1 + t * (x2 - x1))
            hits.sort()
            for index in range(0, len(hits) - 1, 2):
                left = max(0, int(math.ceil(hits[index] - 0.5)))
                right = min(self.width - 1, int(math.floor(hits[index + 1] - 0.5)))
                if right >= left:
                    self.rect(left, y, right - left + 1, 1, colour)

    def get_pixel(self, x, y):
        index = (y * self.width + x) * 3
        return tuple(self.data[index:index + 3])

    def set_pixel(self, x, y, colour):
        index = (y * self.width + x) * 3
        self.data[index:index + 3] = bytes(colour)

    def clean_specks(self, x, y, width, height, background, max_area=3):
        """Remove isolated few-pixel leftovers inside a pictogram panel."""
        remaining = set()
        for yy in range(y + 4, y + height - 4):
            for xx in range(x + 1, x + width - 1):
                if self.get_pixel(xx, yy) != background:
                    remaining.add((xx, yy))
        while remaining:
            start = remaining.pop()
            stack = [start]
            component = [start]
            while stack:
                px, py = stack.pop()
                for neighbour in ((px + 1, py), (px - 1, py), (px, py + 1), (px, py - 1)):
                    if neighbour in remaining:
                        remaining.remove(neighbour)
                        stack.append(neighbour)
                        component.append(neighbour)
            if len(component) <= max_area:
                for px, py in component:
                    self.set_pixel(px, py, background)

    def line(self, x1, y1, x2, y2, colour, thickness=2):
        dx = x2 - x1
        dy = y2 - y1
        steps = max(abs(dx), abs(dy))
        if steps == 0:
            self.rect(x1 - thickness // 2, y1 - thickness // 2, thickness, thickness, colour)
            return
        for index in range(steps + 1):
            x = int(round(x1 + dx * index / steps))
            y = int(round(y1 + dy * index / steps))
            self.rect(x - thickness // 2, y - thickness // 2, thickness, thickness, colour)

    def polygon_outline(self, points, colour, thickness=2):
        for index, point in enumerate(points):
            nxt = points[(index + 1) % len(points)]
            self.line(point[0], point[1], nxt[0], nxt[1], colour, thickness)

    def save_png(self, path):
        raw = bytearray()
        stride = self.width * 3
        for y in range(self.height):
            raw.append(0)  # filter type 0
            raw.extend(self.data[y * stride:(y + 1) * stride])
        compressed = zlib.compress(bytes(raw), 9)

        def chunk(tag, payload):
            return (
                struct.pack(">I", len(payload))
                + tag
                + payload
                + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)
            )

        png = b"\x89PNG\r\n\x1a\n"
        png += chunk(b"IHDR", struct.pack(">IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0))
        png += chunk(b"IDAT", compressed)
        png += chunk(b"IEND", b"")
        with open(path, "wb") as handle:
            handle.write(png)


# ---------------------------------------------------------------------------
# Flat pictograms
# ---------------------------------------------------------------------------

WOOD = (103, 63, 37)
WOOD_LIGHT = (145, 91, 53)
TAN = (219, 161, 105)
TAN_LIGHT = (235, 185, 132)
SKIN_LINE = (139, 88, 51)
BLUE = (35, 92, 151)
LIGHT_BLUE = (86, 145, 197)
GREEN = (46, 119, 82)
FLAME = (226, 92, 36)
FLAME_LIGHT = (249, 190, 57)
SMOKE = (104, 110, 116)
DARK_GREY = (70, 78, 88)
LIGHT_GREY = (189, 196, 202)
BLACK = (24, 28, 34)
GOLD_DARK = (180, 126, 36)
NAVY_LIGHT = (55, 95, 139)


def star_points(cx, cy, outer, inner, points=8, rotation=-math.pi / 2):
    result = []
    for index in range(points * 2):
        radius = outer if index % 2 == 0 else inner
        angle = rotation + index * math.pi / points
        result.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    return result


def icon_peace(canvas, x, y, w, h, accent, tint):
    centre = x + w // 2
    canvas.polygon(
        [(x + 5, y + 88), (x + 32, y + 59), (x + 43, y + 73), (x + 18, y + 103)],
        NAVY_LIGHT,
    )
    canvas.polygon(
        [(x + w - 5, y + 88), (x + w - 32, y + 59), (x + w - 43, y + 73), (x + w - 18, y + 103)],
        GREEN,
    )
    canvas.rect(x + 27, y + 58, 7, 18, CREAM)
    canvas.rect(x + w - 34, y + 58, 7, 18, CREAM)
    canvas.polygon(
        [(x + 31, y + 58), (x + 50, y + 55), (x + 58, y + 66), (x + 52, y + 77), (x + 34, y + 81), (x + 26, y + 72)],
        TAN,
    )
    canvas.polygon(
        [(x + w - 31, y + 58), (x + w - 50, y + 55), (x + w - 58, y + 66), (x + w - 52, y + 77), (x + w - 34, y + 81), (x + w - 26, y + 72)],
        TAN_LIGHT,
    )
    for index in range(3):
        canvas.rect(centre - 9, y + 64 + index * 5, 18, 2, SKIN_LINE)
    canvas.polygon(star_points(centre, y + 34, 12, 5, 4, math.pi / 4), GOLD)


def icon_gavel(canvas, x, y, w, h, accent, tint):
    handle = [(x + 55, y + 35), (x + 67, y + 40), (x + 39, y + 86), (x + 27, y + 81)]
    head = [(x + 50, y + 16), (x + 88, y + 26), (x + 82, y + 48), (x + 44, y + 38)]
    canvas.polygon(handle, WOOD)
    canvas.polygon(head, WOOD_LIGHT)
    canvas.polygon_outline(handle, WOOD, 2)
    canvas.polygon_outline(head, WOOD, 2)
    canvas.rect(x + 64, y + 25, 14, 5, CREAM)
    canvas.rect(x + 20, y + 98, 60, 10, WOOD)
    canvas.rect(x + 24, y + 98, 52, 3, WOOD_LIGHT)


def icon_jobs(canvas, x, y, w, h, accent, tint):
    canvas.rect(x + 18, y + 12, 64, 96, INK)
    canvas.rect(x + 21, y + 15, 58, 90, CREAM)
    canvas.rect(x + 35, y + 7, 30, 10, INK)
    canvas.rect(x + 37, y + 9, 26, 6, accent)
    for index, bar_height in enumerate((24, 36, 49, 62)):
        bar_x = x + 27 + index * 13
        canvas.rect(bar_x, y + 94 - bar_height, 9, bar_height, accent if index < 3 else NAVY_LIGHT)
    canvas.rect(x + 24, y + 95, 50, 3, INK)
    trend = [(x + 27, y + 72), (x + 42, y + 61), (x + 53, y + 65), (x + 72, y + 39)]
    canvas.line(trend[0][0], trend[0][1], trend[1][0], trend[1][1], FLAME, 4)
    canvas.line(trend[1][0], trend[1][1], trend[2][0], trend[2][1], FLAME, 4)
    canvas.line(trend[2][0], trend[2][1], trend[3][0], trend[3][1], FLAME, 4)
    canvas.polygon([(x + 65, y + 38), (x + 79, y + 30), (x + 77, y + 45)], FLAME)


def icon_inflation(canvas, x, y, w, h, accent, tint):
    tag = [(x + 17, y + 50), (x + 57, y + 50), (x + 83, y + 70), (x + 57, y + 90), (x + 17, y + 90)]
    canvas.polygon(tag, accent)
    canvas.polygon_outline(tag, INK, 2)
    canvas.rect(x + 27, y + 63, 7, 7, tint)
    draw_text_centred(canvas, x + 53, y + 55, "%", WHITE, 4)
    canvas.rect(x + 46, y + 26, 5, 22, RED)
    canvas.polygon([(x + 35, y + 34), (x + 48, y + 18), (x + 61, y + 34)], RED)
    canvas.rect(x + 20, y + 98, 60, 5, accent)


def icon_missile(canvas, x, y, w, h, accent, tint):
    # Simple residential tower, with its damaged corner and an impact burst.
    canvas.rect(x + 28, y + 31, 45, 82, DARK_GREY)
    canvas.polygon([(x + 73, y + 31), (x + 73, y + 55), (x + 60, y + 31)], tint)
    for row in range(3):
        for col in range(3):
            if row == 0 and col == 2:
                continue
            canvas.rect(x + 35 + col * 11, y + 42 + row * 17, 6, 8, FLAME_LIGHT)
    canvas.rect(x + 43, y + 99, 12, 14, INK)
    # Crack running down the damaged face.
    canvas.line(x + 60, y + 50, x + 52, y + 63, tint, 3)
    canvas.line(x + 52, y + 63, x + 62, y + 78, tint, 3)
    canvas.line(x + 62, y + 78, x + 55, y + 94, tint, 3)
    # Burst at the top of the tower.
    canvas.polygon(star_points(x + 65, y + 34, 23, 10, 10), FLAME)
    canvas.polygon(star_points(x + 65, y + 34, 14, 6, 10, -math.pi / 2 + 0.15), FLAME_LIGHT)
    canvas.polygon([(x + 74, y + 28), (x + 89, y + 17), (x + 85, y + 33)], SMOKE)
    canvas.polygon([(x + 79, y + 35), (x + 94, y + 29), (x + 88, y + 43)], LIGHT_GREY)


def icon_embassy(canvas, x, y, w, h, accent, tint):
    # Embassy building with the German flag and a damaged wall.
    canvas.rect(x + 27, y + 45, 46, 66, INK)
    canvas.rect(x + 30, y + 48, 40, 60, LIGHT_GREY)
    for row in range(2):
        for col in range(2):
            canvas.rect(x + 36 + col * 14, y + 57 + row * 15, 8, 9, NAVY_LIGHT)
    canvas.rect(x + 44, y + 91, 12, 17, WOOD)
    canvas.rect(x + 50, y + 15, 3, 36, INK)
    canvas.rect(x + 53, y + 17, 32, 20, INK)
    canvas.rect(x + 53, y + 17, 32, 6, BLACK)
    canvas.rect(x + 53, y + 23, 32, 7, RED)
    canvas.rect(x + 53, y + 30, 32, 7, GOLD)
    canvas.rect(x + 53, y + 17, 2, 20, CREAM)
    # Broken corner and smoke.
    canvas.polygon([(x + 70, y + 48), (x + 70, y + 69), (x + 53, y + 48)], tint)
    canvas.polygon(star_points(x + 72, y + 52, 18, 8, 9), FLAME)
    canvas.polygon(star_points(x + 72, y + 52, 10, 4, 9, -math.pi / 2 + 0.2), FLAME_LIGHT)
    canvas.polygon([(x + 78, y + 38), (x + 92, y + 30), (x + 88, y + 44)], SMOKE)
    canvas.line(x + 66, y + 66, x + 60, y + 81, tint, 3)
    canvas.line(x + 60, y + 81, x + 65, y + 94, tint, 3)


def icon_tanker(canvas, x, y, w, h, accent, tint):
    # Sea.
    canvas.rect(x + 4, y + 91, 92, 19, (45, 106, 155))
    canvas.rect(x + 4, y + 91, 92, 4, LIGHT_BLUE)
    canvas.rect(x + 9, y + 99, 22, 3, LIGHT_BLUE)
    canvas.rect(x + 47, y + 102, 27, 3, LIGHT_BLUE)
    canvas.rect(x + 70, y + 97, 18, 3, LIGHT_BLUE)
    # Hull, deck and funnel.
    hull = [(x + 12, y + 67), (x + 88, y + 67), (x + 80, y + 91), (x + 20, y + 91)]
    canvas.polygon(hull, INK)
    canvas.polygon([(x + 17, y + 79), (x + 83, y + 79), (x + 80, y + 91), (x + 20, y + 91)], RED)
    canvas.rect(x + 36, y + 50, 28, 17, CREAM)
    canvas.rect(x + 39, y + 54, 6, 6, NAVY_LIGHT)
    canvas.rect(x + 49, y + 54, 6, 6, NAVY_LIGHT)
    canvas.rect(x + 58, y + 38, 8, 12, WOOD)
    canvas.rect(x + 58, y + 38, 8, 4, RED)
    # Fire on the tanker and a plume of smoke.
    canvas.polygon(star_points(x + 74, y + 55, 19, 8, 9), FLAME)
    canvas.polygon(star_points(x + 74, y + 55, 11, 4, 9, -math.pi / 2 + 0.2), FLAME_LIGHT)
    canvas.polygon([(x + 77, y + 42), (x + 92, y + 31), (x + 87, y + 47)], SMOKE)
    canvas.polygon([(x + 83, y + 28), (x + 97, y + 22), (x + 92, y + 36)], LIGHT_GREY)


def icon_hanukkah(canvas, x, y, w, h, accent, tint):
    gold = (221, 166, 49)
    # Base and stem.
    canvas.polygon([(x + 27, y + 109), (x + 73, y + 109), (x + 65, y + 101), (x + 35, y + 101)], gold)
    canvas.rect(x + 47, y + 68, 6, 34, gold)
    # The row of candle holders.
    canvas.rect(x + 13, y + 71, 74, 6, gold)
    canvas.polygon([(x + 13, y + 77), (x + 24, y + 77), (x + 20, y + 84), (x + 13, y + 84)], gold)
    canvas.polygon([(x + 87, y + 77), (x + 76, y + 77), (x + 80, y + 84), (x + 87, y + 84)], gold)
    candle_positions = [15, 24, 33, 42, 50, 58, 67, 76, 85]
    for index, candle_x in enumerate(candle_positions):
        is_center = index == 4
        top = y + (36 if is_center else 48)
        candle_height = (68 if is_center else 23)
        colour = NAVY_LIGHT if index % 2 == 0 else WHITE
        canvas.rect(x + candle_x, top, 5, candle_height, colour)
        canvas.rect(x + candle_x, top, 5, 3, CREAM)
        flame_cx = x + candle_x + 2
        flame_top = top - 11
        canvas.polygon(
            [(flame_cx, flame_top), (flame_cx + 6, flame_top + 6), (flame_cx, flame_top + 12), (flame_cx - 6, flame_top + 6)],
            FLAME,
        )
        canvas.polygon(
            [(flame_cx, flame_top + 3), (flame_cx + 3, flame_top + 7), (flame_cx, flame_top + 10), (flame_cx - 3, flame_top + 7)],
            FLAME_LIGHT,
        )


ICONS = {
    "peace": icon_peace,
    "gavel": icon_gavel,
    "jobs": icon_jobs,
    "inflation": icon_inflation,
    "missile": icon_missile,
    "embassy": icon_embassy,
    "tanker": icon_tanker,
    "hanukkah": icon_hanukkah,
}


# ---------------------------------------------------------------------------
# Page and cards
# ---------------------------------------------------------------------------

STORIES = [
    {
        "region": "AFRICA",
        "field": "DIPLOMACY",
        "icon": "peace",
        "scale": 4,
        "label": "RWANDA-DRC PEACE DEAL",
        "sub": "TRUMP SIGNS IN WASHINGTON",
    },
    {
        "region": "ASIA",
        "field": "POLITICS",
        "icon": "gavel",
        "scale": 4,
        "label": "SARA DUTERTE TESTIFIES",
        "sub": "PHILIPPINES VP IMPEACHMENT",
    },
    {
        "region": "AMERICAS",
        "field": "ECONOMY",
        "icon": "jobs",
        "scale": 4,
        "label": "US JOBS REPORT RELEASED TODAY",
        "sub": "08:30 ET RELEASE",
    },
    {
        "region": "EUROPE",
        "field": "ECONOMY",
        "icon": "inflation",
        "scale": 4,
        "label": "UK INFLATION FIGURES TODAY",
        "sub": "OFFICIAL DATA PUBLISHED",
    },
    {
        "region": "MIDDLE EAST",
        "field": "SECURITY",
        "icon": "missile",
        "scale": 4,
        "label": "MISSILE DEBRIS HITS RIYADH",
        "sub": "HOUTHI: 4 HURT IN TOWER",
    },
    {
        "region": "EUROPE",
        "field": "WAR",
        "icon": "embassy",
        "scale": 4,
        "label": "RUSSIA STRIKES KILL ABOUT 25",
        "sub": "KYIV: GERMAN EMBASSY HIT",
    },
    {
        "region": "MIDDLE EAST",
        "field": "ENERGY",
        "icon": "tanker",
        "scale": 4,
        "label": "HORMUZ TANKER ATTACKS",
        "sub": "IRAN BLOCKADE STANDOFF",
    },
    {
        "region": "WORLD",
        "field": "RELIGION",
        "icon": "hanukkah",
        "scale": 4,
        "label": "HANUKKAH BEGINS TONIGHT",
        "sub": "FESTIVAL OF LIGHTS",
    },
]


def draw_masthead(canvas):
    # Main title band.
    canvas.rect(20, 18, 984, 88, NAVY)
    canvas.rect(20, 18, 984, 4, RED)
    draw_text_centred(canvas, WIDTH // 2, 29, "WORLD NEWS", CREAM, 6, max_width=920)
    draw_text_centred(canvas, WIDTH // 2, 80, "GLOBAL EDITION", GOLD, 3, max_width=920)
    # Date highlight band. Friday is the correct weekday for 4 Dec 2026.
    canvas.rect(20, 110, 984, 54, RED)
    canvas.rect(20, 110, 984, 3, GOLD)
    draw_text_centred(canvas, WIDTH // 2, 116, "FRIDAY 4 DECEMBER 2026", WHITE, 6, max_width=960)
    # A slim rule separates the masthead from the cards.
    canvas.rect(20, 170, 984, 3, INK)


def draw_card(canvas, story, x, y, width, height):
    region = REGION[story["region"]]
    accent = region["accent"]
    tint = region["tint"]
    header_height = 32
    # Solid offset shadow keeps the paper look without transparency.
    canvas.rect(x + 5, y + 5, width, height, SHADOW)
    canvas.rect(x, y, width, height, INK)
    canvas.rect(x + 2, y + 2, width - 4, height - 4, CARD)
    canvas.rect(x + 2, y + 2, width - 4, header_height - 2, accent)
    draw_text(canvas, x + 14, y + 6, story["region"], CREAM, 3, max_width=300)
    field_width = text_width(story["field"], 3)
    draw_text(canvas, x + width - 14 - field_width, y + 6, story["field"], CREAM, 3, max_width=180)
    # Pictogram panel.
    icon_x = x + 14
    icon_y = y + 46
    icon_w = 100
    icon_h = 120
    canvas.rect(icon_x, icon_y, icon_w, icon_h, tint)
    canvas.rect(icon_x, icon_y, icon_w, 3, accent)
    canvas.rect(icon_x, icon_y + icon_h - 3, icon_w, 3, accent)
    ICONS[story["icon"]](canvas, icon_x, icon_y, icon_w, icon_h, accent, tint)
    canvas.clean_specks(icon_x, icon_y, icon_w, icon_h, tint)
    # Label block, wrapped to the available measure and centred vertically.
    body_y = y + header_height
    body_h = height - header_height
    scale = story["scale"]
    sub_scale = 3
    text_x = x + 128
    text_max = width - 128 - 14
    label_lines = wrap_text(story["label"], scale, text_max)
    sub_lines = wrap_text(story["sub"], sub_scale, text_max)
    if not label_lines or not sub_lines:
        raise ValueError("empty story label or sub-line")
    label_line_h = 7 * scale
    label_step = label_line_h + 6
    label_height = label_line_h * len(label_lines) + 6 * (len(label_lines) - 1)
    sub_line_h = 7 * sub_scale
    sub_step = sub_line_h + 5
    sub_height = sub_line_h * len(sub_lines) + 5 * (len(sub_lines) - 1)
    sub_gap = 9
    block_height = label_height + sub_gap + sub_height
    if block_height > body_h - 6:
        raise ValueError("story text does not fit the card: %r" % (story["label"],))
    text_y = body_y + (body_h - block_height) // 2
    for index, line in enumerate(label_lines):
        draw_text(canvas, text_x, text_y + index * label_step, line, INK, scale, max_width=text_max)
    sub_y = text_y + label_height + sub_gap
    for index, line in enumerate(sub_lines):
        draw_text(canvas, text_x, sub_y + index * sub_step, line, MUTED, sub_scale, max_width=text_max)


def draw_ticker(canvas):
    y = 936
    canvas.rect(20, y, 984, 68, NAVY)
    canvas.rect(20, y, 984, 4, RED)
    draw_text(canvas, 28, y + 9, "ALSO TODAY", GOLD, 3, max_width=900)
    draw_text(
        canvas,
        28,
        y + 36,
        "UN NUCLEAR BAN TREATY REVIEW CONCLUDES IN NEW YORK",
        WHITE,
        3,
        max_width=968,
    )


def build(path):
    canvas = Canvas(WIDTH, HEIGHT, PAPER)
    # A very light page border.
    canvas.rect(8, 8, WIDTH - 16, HEIGHT - 16, (224, 218, 205))
    canvas.rect(12, 12, WIDTH - 24, HEIGHT - 24, PAPER)
    draw_masthead(canvas)
    gap = 16
    card_w = (WIDTH - 40 - gap) // 2
    card_h = 180
    row_gap = 12
    for index, story in enumerate(STORIES):
        col = index % 2
        row = index // 2
        x = 20 + col * (card_w + gap)
        y = 180 + row * (card_h + row_gap)
        draw_card(canvas, story, x, y, card_w, card_h)
    draw_ticker(canvas)
    canvas.save_png(path)


def main():
    output_dir = os.environ.get("OUT_DIR") or os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(output_dir, exist_ok=True)
    build(os.path.join(output_dir, "entry.png"))


if __name__ == "__main__":
    main()
