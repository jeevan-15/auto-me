"""Hand-drawn chalk icons and a stick-figure "you". Everything is strokes, so it can draw itself
on screen and wobble ("boil") like real doodle animation. Coordinates live in a 100x100 box."""
import math
import random
from functools import lru_cache

from PIL import Image, ImageDraw

import config


def L(*pts):
    return [(float(pts[i]), float(pts[i + 1])) for i in range(0, len(pts), 2)]


def E(cx, cy, rx, ry=None, a0=0, a1=360):
    ry = rx if ry is None else ry
    steps = max(8, int(abs(a1 - a0) / 12))
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / steps)),
             cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / steps))) for i in range(steps + 1)]


def R(x0, y0, x1, y1):
    return L(x0, y0, x1, y0, x1, y1, x0, y1, x0, y0)


def _spikes(cx, cy, r0, r1, n):
    return [L(cx + r0 * math.cos(a), cy + r0 * math.sin(a), cx + r1 * math.cos(a), cy + r1 * math.sin(a))
            for a in (i * math.tau / n for i in range(n))]


ICONS = {
    "brain": [L(50, 18, 36, 14, 24, 22, 14, 34, 12, 48, 18, 62, 28, 70, 40, 76, 50, 72), L(50, 18, 64, 14, 76, 22, 86, 34, 88, 48, 82, 62, 72, 70, 60, 76, 50, 72),
              L(50, 18, 46, 30, 54, 42, 46, 54, 50, 72), L(24, 40, 34, 36, 38, 46), L(22, 56, 34, 54), L(76, 40, 66, 36, 62, 46), L(78, 56, 66, 54), L(56, 76, 60, 88)],
    "heart": [L(50, 86, 16, 52, 12, 34, 22, 20, 36, 18, 50, 32, 64, 18, 78, 20, 88, 34, 84, 52, 50, 86)],
    "eye": [L(8, 50, 24, 32, 50, 24, 76, 32, 92, 50, 76, 68, 50, 76, 24, 68, 8, 50), E(50, 50, 17), E(50, 50, 6)],
    "ear": [E(52, 40, 26, 30, 160, 400), L(70, 62, 62, 72, 58, 86, 46, 90, 38, 82), E(50, 42, 12, 16, 180, 420), L(56, 56, 46, 62)],
    "nose": [L(48, 10, 46, 40, 30, 66, 34, 76, 44, 74, 50, 82, 58, 74, 68, 76, 72, 66, 60, 52)],
    "mouth": [L(14, 44, 32, 34, 50, 42, 68, 34, 86, 44), L(14, 44, 30, 70, 50, 76, 70, 70, 86, 44), L(14, 44, 86, 44), L(34, 45, 36, 56, 48, 57, 49, 45), L(51, 45, 52, 57, 64, 56, 66, 45)],
    "tooth": [L(26, 20, 40, 14, 50, 22, 60, 14, 74, 20, 80, 40, 68, 60, 66, 88, 58, 86, 50, 62, 42, 86, 34, 88, 32, 60, 20, 40, 26, 20)],
    "hand": [L(32, 90, 28, 66, 14, 48, 20, 42, 34, 54, 30, 20, 39, 18, 45, 48, 46, 10, 56, 10, 57, 48, 62, 16, 71, 18, 68, 52, 76, 30, 84, 34, 76, 70, 66, 90, 32, 90)],
    "bone": [L(28, 40, 72, 40), L(28, 60, 72, 60), E(20, 36, 10, a0=40, a1=330), E(20, 64, 10, a0=30, a1=320), E(80, 36, 10, a0=210, a1=500), E(80, 64, 10, a0=220, a1=510)],
    "stomach": [L(40, 8, 42, 26, 60, 24, 78, 34, 84, 54, 74, 74, 52, 84, 30, 80, 20, 68, 10, 70), L(52, 10, 52, 32, 40, 40, 36, 54, 24, 60, 12, 58), E(56, 56, 7), E(68, 46, 4)],
    "lungs": [L(50, 10, 50, 40, 38, 50), L(50, 40, 62, 50), L(40, 26, 24, 34, 12, 58, 14, 84, 30, 86, 44, 74, 44, 40, 40, 26), L(60, 26, 76, 34, 88, 58, 86, 84, 70, 86, 56, 74, 56, 40, 60, 26)],
    "cell": [E(50, 50, 42, 36), E(42, 46, 13), E(42, 46, 4), E(68, 40, 8, 4), E(64, 66, 10, 5), E(30, 68, 4)],
    "germ": [E(50, 50, 24)] + _spikes(50, 50, 24, 40, 10) + [E(42, 44, 4), E(60, 44, 4), L(40, 62, 46, 56, 52, 62, 58, 56)],
    "atom": [E(50, 50, 42, 16), [(50 + 42 * math.cos(t) * 0.5 - 16 * math.sin(t) * 0.866, 50 + 42 * math.cos(t) * 0.866 + 16 * math.sin(t) * 0.5) for t in (i / 30 * math.tau for i in range(31))],
             [(50 - 42 * math.cos(t) * 0.5 - 16 * math.sin(t) * 0.866, 50 + 42 * math.cos(t) * 0.866 - 16 * math.sin(t) * 0.5) for t in (i / 30 * math.tau for i in range(31))], E(50, 50, 7)],
    "bulb": [E(50, 38, 26, a0=120, a1=420), L(37, 61, 40, 74, 60, 74, 63, 61), L(41, 81, 59, 81), L(44, 88, 56, 88), L(42, 44, 50, 56, 58, 44), L(12, 38, 4, 38), L(88, 38, 96, 38), L(22, 12, 16, 6), L(78, 12, 84, 6)],
    "question": [L(30, 28, 36, 14, 52, 10, 68, 18, 70, 32, 62, 44, 52, 50, 50, 68), E(50, 85, 4)],
    "clock": [E(50, 50, 42), L(50, 50, 50, 22), L(50, 50, 70, 60), L(50, 10, 50, 16), L(90, 50, 84, 50), L(50, 90, 50, 84), L(10, 50, 16, 50)],
    "coffee": [L(22, 40, 26, 82, 36, 90, 58, 90, 68, 82, 72, 40, 22, 40), E(74, 57, 14, 13, -90, 100), L(34, 30, 30, 22, 36, 14, 32, 6), L(48, 32, 44, 22, 50, 14, 46, 6), L(62, 30, 58, 22, 64, 14, 60, 6)],
    "food": [L(10, 30, 50, 90, 90, 30), L(10, 30, 30, 20, 50, 17, 70, 20, 90, 30), L(14, 36, 34, 27, 50, 25, 66, 27, 86, 36), E(38, 42, 6), E(62, 45, 6), E(50, 64, 6)],
    "apple": [L(50, 32, 34, 22, 18, 30, 14, 50, 22, 74, 38, 90, 50, 82, 62, 90, 78, 74, 86, 50, 82, 30, 66, 22, 50, 32), L(50, 32, 52, 12), L(52, 16, 66, 6, 74, 14, 60, 22, 52, 16)],
    "onion": [L(50, 18, 22, 38, 14, 60, 26, 80, 50, 86, 74, 80, 86, 60, 78, 38, 50, 18, 46, 6), L(50, 18, 36, 46, 36, 70, 46, 86), L(50, 18, 64, 46, 64, 70, 54, 86), L(40, 88, 36, 96), L(52, 88, 52, 96), L(62, 87, 68, 94)],
    "phone": [R(28, 8, 72, 92), L(28, 20, 72, 20), L(28, 78, 72, 78), E(50, 85, 4)],
    "mic": [E(50, 28, 16, a0=180, a1=360), L(34, 28, 34, 48), L(66, 28, 66, 48), E(50, 48, 16, a0=0, a1=180), E(50, 50, 26, a0=10, a1=170), L(50, 76, 50, 90), L(34, 90, 66, 90), L(38, 34, 62, 34), L(38, 44, 62, 44)],
    "speaker": [L(12, 38, 28, 38, 50, 18, 50, 82, 28, 62, 12, 62, 12, 38), E(50, 50, 18, a0=-50, a1=50), E(50, 50, 30, a0=-50, a1=50), E(50, 50, 42, a0=-50, a1=50)],
    "music": [E(28, 74, 12, 9), E(72, 66, 12, 9), L(40, 74, 40, 22, 84, 14, 84, 66), L(40, 34, 84, 26)],
    "bed": [L(8, 30, 8, 86), L(8, 64, 92, 64, 92, 86), L(92, 72, 8, 72), E(24, 54, 10, 8), L(36, 64, 40, 48, 80, 50, 92, 64), L(66, 30, 78, 30, 66, 42, 78, 42), L(82, 10, 94, 10, 82, 22, 94, 22)],
    "moon": [E(50, 50, 40, a0=60, a1=300), E(72, 50, 32, 35, 100, 260)],
    "sun": [E(50, 50, 22)] + _spikes(50, 50, 30, 44, 10),
    "cloud": [L(22, 70, 10, 60, 14, 46, 28, 44, 32, 28, 50, 22, 64, 30, 70, 40, 86, 42, 92, 56, 82, 70, 22, 70)],
    "rain": [L(22, 52, 10, 42, 14, 30, 30, 28, 36, 14, 56, 12, 66, 24, 84, 26, 90, 42, 80, 52, 22, 52), L(30, 62, 24, 78), L(48, 66, 42, 86), L(66, 62, 60, 78), L(80, 68, 76, 84)],
    "drop": [L(50, 8, 30, 42, 22, 62, 28, 80, 50, 92, 72, 80, 78, 62, 70, 42, 50, 8), E(50, 66, 16, a0=100, a1=170)],
    "fire": [L(50, 92, 26, 82, 18, 62, 30, 42, 34, 56, 40, 30, 54, 8, 56, 34, 68, 44, 74, 28, 84, 56, 76, 82, 50, 92), L(50, 88, 38, 74, 46, 58, 52, 68, 60, 56, 66, 74, 50, 88)],
    "snowflake": _spikes(50, 50, 0, 42, 6) + [E(50, 50, 24, a0=a, a1=a + 1) for a in (0,)] + [L(50, 22, 40, 14), L(50, 22, 60, 14), L(50, 78, 40, 86), L(50, 78, 60, 86), L(26, 36, 24, 24), L(74, 64, 76, 76), L(74, 36, 76, 24), L(26, 64, 24, 76)],
    "lightning": [L(58, 6, 24, 56, 46, 56, 38, 94, 78, 40, 54, 40, 68, 6, 58, 6)],
    "magnet": [L(18, 20, 18, 56), E(50, 56, 32, 32, 180, 0), L(82, 56, 82, 20), L(36, 20, 36, 56), E(50, 56, 14, 14, 180, 0), L(64, 56, 64, 20), R(18, 8, 36, 24), R(64, 8, 82, 24)],
    "thermometer": [L(42, 16, 42, 62), L(58, 16, 58, 62), E(50, 16, 8, a0=180, a1=360), E(50, 76, 17, a0=-62, a1=242), L(50, 40, 50, 74), E(50, 76, 7), L(62, 26, 72, 26), L(62, 40, 72, 40), L(62, 54, 72, 54)],
    "cat": [L(24, 44, 20, 12, 40, 28, 60, 28, 80, 12, 76, 44), E(50, 56, 30, 28), E(40, 50, 4), E(60, 50, 4), L(46, 62, 50, 66, 54, 62), L(44, 70, 50, 66, 56, 70), L(10, 56, 32, 62), L(10, 70, 32, 68), L(90, 56, 68, 62), L(90, 70, 68, 68)],
    "dog": [E(50, 52, 28, 32), L(28, 30, 10, 34, 10, 66, 24, 68), L(72, 30, 90, 34, 90, 66, 76, 68), E(40, 46, 4), E(60, 46, 4), E(50, 62, 8, 6), L(50, 68, 50, 76), L(42, 80, 50, 76, 58, 80), L(48, 80, 50, 90, 56, 82)],
    "bird": [L(14, 56, 30, 40, 52, 36, 66, 22, 80, 28, 78, 40, 94, 44, 78, 48, 70, 68, 48, 76, 28, 68, 6, 76, 14, 56), E(70, 32, 3), L(34, 52, 52, 64, 66, 52), L(46, 76, 44, 92), L(58, 74, 60, 92)],
    "fish": [L(10, 50, 28, 30, 54, 26, 76, 40, 94, 22, 90, 50, 94, 78, 76, 60, 54, 74, 28, 70, 10, 50), E(28, 44, 4), L(42, 36, 46, 50, 42, 64)],
    "tree": [R(44, 60, 56, 92), E(50, 36, 26, 24), E(30, 48, 16, a0=60, a1=290), E(70, 48, 16, a0=250, a1=480), L(18, 92, 82, 92)],
    "car": [L(8, 70, 10, 52, 24, 48, 36, 30, 66, 30, 78, 48, 92, 54, 92, 70, 8, 70), L(30, 48, 40, 36, 50, 36, 50, 48, 30, 48), L(56, 36, 64, 36, 72, 48, 56, 48, 56, 36), E(28, 72, 10), E(74, 72, 10)],
    "plane": [L(8, 56, 20, 46, 40, 46, 56, 14, 66, 14, 58, 46, 80, 46, 90, 30, 96, 30, 90, 52, 80, 60, 56, 60, 66, 86, 56, 86, 38, 60, 16, 62, 8, 56)],
    "rocket": [L(50, 6, 66, 28, 66, 70, 34, 70, 34, 28, 50, 6), E(50, 38, 9), L(34, 52, 18, 74, 34, 68), L(66, 52, 82, 74, 66, 68), L(40, 74, 44, 92, 50, 80, 56, 94, 60, 74)],
    "ball": [E(50, 50, 40), E(50, 10, 40, 40, 40, 140), E(50, 90, 40, 40, 220, 320), L(10, 50, 90, 50)],
    "book": [L(50, 24, 34, 16, 10, 18, 10, 78, 34, 76, 50, 84, 66, 76, 90, 78, 90, 18, 66, 16, 50, 24, 50, 84), L(18, 32, 40, 32), L(18, 46, 40, 46), L(60, 32, 82, 32), L(60, 46, 82, 46)],
    "soap": [E(36, 60, 28), E(72, 38, 18), E(66, 76, 12), E(28, 50, 10, a0=180, a1=270), E(66, 32, 7, a0=180, a1=270)],
    "mirror": [E(50, 40, 28, 34), L(50, 74, 50, 92), L(34, 92, 66, 92), L(38, 30, 52, 18), L(40, 44, 62, 24)],
    "wave": [L(4, 50, 14, 30, 24, 50, 34, 70, 44, 50, 54, 30, 64, 50, 74, 70, 84, 50, 96, 34)],
    "magnifier": [E(40, 40, 28), E(40, 40, 18, a0=180, a1=260), L(60, 62, 90, 92), L(66, 56, 96, 86)],
    "cross": [L(16, 16, 84, 84), L(84, 16, 16, 84)],
    "check": [L(12, 54, 38, 80, 88, 20)],
    "arrow": [L(8, 50, 86, 50), L(64, 30, 90, 50, 64, 70)],
    "star": [[(50 + (44 if i % 2 == 0 else 18) * math.sin(i * math.pi / 5), 52 - (44 if i % 2 == 0 else 18) * math.cos(i * math.pi / 5)) for i in range(11)]],
    "skeleton_key": [E(28, 50, 18), E(28, 50, 7), L(46, 50, 92, 50), L(74, 50, 74, 68), L(86, 50, 86, 64)],
}

ALIASES = {
    "sound": "speaker", "voice": "mic", "ears": "ear", "eyes": "eye", "sleep": "bed", "dream": "bed", "night": "moon",
    "water": "drop", "tear": "drop", "sweat": "drop", "cold": "snowflake", "ice": "snowflake", "heat": "fire", "hot": "fire",
    "idea": "bulb", "time": "clock", "virus": "germ", "bacteria": "germ", "body": "bone", "blood": "drop", "skin": "hand",
    "finger": "hand", "teeth": "tooth", "stomach_growl": "stomach", "electricity": "lightning", "sky": "cloud",
    "animal": "cat", "computer": "phone", "screen": "phone", "science": "atom", "molecule": "atom", "search": "magnifier",
    "love": "heart", "breath": "lungs", "air": "wave", "drink": "coffee", "pizza": "food", "space": "rocket",
}


def resolve(name: str) -> str:
    key = (name or "").strip().lower().replace(" ", "_")
    if key in ICONS:
        return key
    if key.rstrip("s") in ICONS:
        return key.rstrip("s")
    if key in ALIASES:
        return ALIASES[key]
    return "question"


MOODS = ["happy", "sad", "shocked", "confused", "sleepy", "angry", "cool"]


def stick_figure(mood: str, step: int) -> list:
    """The "you" character. step (0-3) animates a little bounce and arm wiggle."""
    bob = (0, 2, 0, -2)[step % 4]
    swing = (0, 6, 0, -6)[step % 4]
    hy = 24 + bob
    strokes = [E(50, hy, 17), L(50, hy + 17, 50, 66 + bob / 2), L(50, 66 + bob / 2, 34, 94), L(50, 66 + bob / 2, 66, 94)]
    if mood in ("shocked", "happy"):
        strokes += [L(50, 50 + bob, 34, 42 - swing, 24, 24 - swing), L(50, 50 + bob, 66, 42 + swing, 76, 24 + swing)]
    elif mood == "confused":
        strokes += [L(50, 50 + bob, 36, 60, 28, 76 + swing / 2), L(50, 50 + bob, 74, 52, 68, 28 + swing / 2)]
    else:
        strokes += [L(50, 50 + bob, 34, 62 + swing / 2, 28, 76), L(50, 50 + bob, 66, 62 - swing / 2, 72, 76)]
    eyes = {"happy": [E(43, hy - 4, 2), E(57, hy - 4, 2), E(50, hy + 2, 9, 7, 20, 160)],
            "sad": [E(43, hy - 4, 2), E(57, hy - 4, 2), E(50, hy + 12, 8, 6, 200, 340)],
            "shocked": [E(43, hy - 5, 3.5), E(57, hy - 5, 3.5), E(50, hy + 7, 4, 6)],
            "confused": [E(43, hy - 4, 2), E(57, hy - 5, 3.5), L(43, hy + 8, 47, hy + 5, 52, hy + 9, 57, hy + 6)],
            "sleepy": [L(39, hy - 3, 47, hy - 3), L(53, hy - 3, 61, hy - 3), E(50, hy + 7, 3, 3), L(70, 6, 80, 6, 70, 16, 80, 16)],
            "angry": [L(39, hy - 9, 47, hy - 5), L(61, hy - 9, 53, hy - 5), E(43, hy - 2, 2), E(57, hy - 2, 2), L(42, hy + 8, 58, hy + 8)],
            "cool": [R(37, hy - 8, 48, hy - 1), R(52, hy - 8, 63, hy - 1), L(48, hy - 5, 52, hy - 5), E(52, hy + 3, 8, 5, 20, 140)]}
    return strokes + eyes.get(mood, eyes["happy"])


def _wobble(strokes: list, seed: int, amount: float = 0.9) -> list:
    rnd = random.Random(seed)
    out = []
    for stroke in strokes:
        dense = [stroke[0]]
        for (x0, y0), (x1, y1) in zip(stroke, stroke[1:]):
            n = max(1, int(math.hypot(x1 - x0, y1 - y0) / 7))
            dense += [(x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n) for i in range(1, n + 1)]
        out.append([(x + rnd.uniform(-amount, amount), y + rnd.uniform(-amount, amount)) for x, y in dense])
    return out


def _render(strokes: list, size: int, color: tuple, progress: float, width: float) -> Image.Image:
    scale = 2
    pad = int(size * 0.08) + 8
    side = (size + 2 * pad) * scale
    img = Image.new("RGBA", (side, side), color + (0,))
    d = ImageDraw.Draw(img)
    k = size / 100 * scale
    w = max(3, int(width * scale))
    total = sum(len(s) - 1 for s in strokes)
    budget = total * progress
    for stroke in strokes:
        if budget <= 0:
            break
        n = min(len(stroke) - 1, int(math.ceil(budget)))
        budget -= len(stroke) - 1
        pts = [(pad * scale + x * k, pad * scale + y * k) for x, y in stroke[: n + 1]]
        if len(pts) > 1:
            d.line(pts, fill=color + (255,), width=w, joint="curve")
            for x, y in (pts[0], pts[-1]):
                d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=color + (255,))
    return img.resize((side // scale, side // scale), Image.Resampling.BOX)


@lru_cache(maxsize=600)
def icon(name: str, size: int, color: tuple, frame: int, progress: int = 20) -> Image.Image:
    """frame (0-2) selects the wobble, progress (0-20) how much has been drawn."""
    name = resolve(name)
    return _render(_wobble(ICONS[name], hash_seed(name) + frame), size, color, progress / 20, max(4, size / 45))


@lru_cache(maxsize=300)
def figure(mood: str, size: int, frame: int, progress: int = 20) -> Image.Image:
    return _render(_wobble(stick_figure(mood, frame), 77 + frame % 3, 0.7), size, config.CHALK,
                   progress / 20, max(5, size / 48))


def hash_seed(text: str) -> int:
    return sum((i + 1) * ord(c) for i, c in enumerate(text))  # stable across processes
