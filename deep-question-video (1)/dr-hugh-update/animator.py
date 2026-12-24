"""Dr. Hugh's chalkboard world. Every frame is a pure function of (shot, local time)."""
import math
import random
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from multiprocessing import cpu_count

from PIL import Image, ImageDraw, ImageFont

import config
import doodles

W, H, FPS = config.WIDTH, config.HEIGHT, config.FPS
CX = W // 2


def clamp(x, lo=0.0, hi=1.0):
    return max(lo, min(hi, x))


def ease(x):
    return 1 - (1 - clamp(x)) ** 3


def back(x):
    x = clamp(x)
    return max(0.0, 1 + 2.7 * (x - 1) ** 3 + 1.7 * (x - 1) ** 2)


@lru_cache(maxsize=64)
def font(size: int):
    return ImageFont.truetype(str(config.FONT_FILE), size)


# ------------------------------------------------------------------ cached sprites
@lru_cache(maxsize=256)
def text_sprite(text: str, size: int, color: tuple, max_width: int, max_lines: int = 3) -> Image.Image:
    words = text.split() or [" "]
    while True:
        f, lines, line = font(size), [], ""
        for word in words:
            trial = f"{line} {word}".strip()
            if f.getlength(trial) <= max_width or not line:
                line = trial
            else:
                lines.append(line)
                line = word
        lines.append(line)
        if (len(lines) <= max_lines and all(f.getlength(x) <= max_width for x in lines)) or size <= 24:
            break
        size -= 4
    lines = lines[:max_lines]
    stroke = max(3, size // 14)
    lh = int(size * 1.05)
    width = int(max(f.getlength(x) for x in lines)) + stroke * 4 + 8
    img = Image.new("RGBA", (width, lh * len(lines) + stroke * 4 + size // 3), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i, row in enumerate(lines):
        d.text((width / 2, stroke * 2 + i * lh), row, font=f, fill=color + (255,), anchor="ma",
               stroke_width=stroke, stroke_fill=(10, 16, 30, 255))
    return img


@lru_cache(maxsize=40)
def pose_sprite(pose: str, variant: str, height: int, flip: bool) -> Image.Image:
    base = Image.open(config.ASSET_DIR / f"{pose}.png").convert("RGBA")
    closed = config.ASSET_DIR / f"{pose}_closed.png"
    if variant.startswith("closed") and closed.exists():
        base = Image.open(closed).convert("RGBA")
    if variant.endswith("blink"):
        base.alpha_composite(Image.open(config.ASSET_DIR / f"{pose}_blink.png").convert("RGBA"))
    if flip:
        base = base.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    return base.resize((round(base.width * height / base.height), height), Image.Resampling.LANCZOS)


@lru_cache(maxsize=96)
def rotated_pose(pose: str, variant: str, height: int, flip: bool, angle: int) -> Image.Image:
    """angle is in half degrees so the cache stays small."""
    sprite = pose_sprite(pose, variant, height, flip)
    if angle == 0:
        return sprite
    return sprite.rotate(angle / 2, Image.Resampling.BICUBIC, center=(sprite.width / 2, sprite.height))


def paste(img, sprite, cx, cy, scale=1.0, angle=0.0):
    """Paste centred at (cx, cy), optionally scaled and rotated."""
    if scale <= 0.03:
        return
    if abs(scale - 1) > 0.01:
        sprite = sprite.resize((max(1, int(sprite.width * scale)), max(1, int(sprite.height * scale))),
                               Image.Resampling.BILINEAR)
    if abs(angle) > 0.3:
        sprite = sprite.rotate(angle, Image.Resampling.BILINEAR, expand=True)
    img.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), sprite)


def say(img, value, cx, cy, size, color=config.CHALK, t=1.0, delay=0.0, width=900, lines=3, tilt=0.0):
    """Pop-in text."""
    p = (t - delay) / 0.28
    if value and p > 0:
        paste(img, text_sprite(value, size, color, width, lines), cx, cy, back(p), tilt)


def draw_icon(img, name, cx, cy, size, t, delay=0.0, color=config.CHALK, float_amp=7, phase=0.0, scale=1.0):
    """Icon that sketches itself, then keeps boiling and floating."""
    p = (t - delay) / 0.55
    if p <= 0:
        return
    sprite = doodles.icon(name, size, color, int((t + phase) * 8) % 3, min(20, max(1, int(p * 20))))
    bob = float_amp * math.sin((t + phase) * 2.6)
    paste(img, sprite, cx, cy + bob, scale, 3 * math.sin((t + phase) * 1.9))


def draw_you(img, mood, cx, cy, size, t, delay=0.0, caption="YOU"):
    p = (t - delay) / 0.6
    if p <= 0:
        return
    sprite = doodles.figure(mood, size, int((t - delay) * 6) % 4, min(20, max(1, int(p * 20))))
    shake = 6 * math.sin(t * 38) if mood in ("shocked", "angry") else 0
    paste(img, sprite, cx + shake, cy)
    say(img, caption, cx, cy + size * 0.6, 46, config.YELLOW, t, delay + 0.4, 300, 1)


# ------------------------------------------------------------------ Dr. Hugh
def hugh(img, shot, t, side, height, pose=None, enter=True):
    pose = pose or shot["pose"]
    env = shot.get("envelope") or [0]
    index = min(len(env) - 1, int(t * FPS))
    talking = env[index] > 0.28 and int(t * 9) % 2 == 0
    blink = (t + shot["index"] * 0.77) % 3.1 < 0.13
    variant = ("open" if talking or env[index] > 0.75 else "closed") + ("_blink" if blink else "")
    # keep the flat (cut) edge of each cut-out toward the screen border
    flip = side == "left" and pose in ("thinking", "mindblown")
    bounce = 7 * env[index] + 5 * math.sin(t * 2.2)
    angle = int(round((1.1 * math.sin(t * 1.7) + (1.5 if talking else 0) * math.sin(t * 5)) * 2))
    sprite = rotated_pose(pose, variant, height, flip, angle)
    margin = -8 if pose in ("thinking", "mindblown") else 40
    if side == "left":
        x = margin
    elif side == "right":
        x = W - sprite.width - margin
    else:
        x = (W - sprite.width) // 2
    slide = 1 - back(t / 0.45) if enter and shot.get("enter") else 0
    x += int(slide * (-sprite.width if side == "left" else sprite.width))
    full_body = pose == "explain"
    # waist-up cut-outs always extend below the frame so the cut edge never shows
    y = H - sprite.height + (-12 if full_body else 34) - int(bounce if full_body else bounce - 12)
    img.paste(sprite, (x, y), sprite)


# ------------------------------------------------------------------ background and HUD
@lru_cache(maxsize=4)
def board(variant: int) -> Image.Image:
    rnd = random.Random(100 + variant)
    top, bottom = config.BOARD_TOP, config.BOARD_BOTTOM
    column = Image.new("RGB", (1, H))
    column.putdata([tuple(int(a + (b - a) * y / H) for a, b in zip(top, bottom)) for y in range(H)])
    img = column.resize((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=(150, 180, 215, 16), width=1)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=(150, 180, 215, 16), width=1)
    names = ["atom", "question", "magnifier", "star", "bulb", "clock", "wave", "cell"]
    for _ in range(14):
        sprite = doodles.icon(rnd.choice(names), rnd.randint(60, 130), (135, 160, 190), rnd.randrange(3))
        faded = sprite.copy()
        faded.putalpha(sprite.getchannel("A").point(lambda a: a * 36 // 255))
        paste(img, faded, rnd.randint(40, W - 40), rnd.randint(100, H - 100), 1.0, rnd.uniform(-25, 25))
    f = font(46)
    formulas = ["a = cn\u00b2 + 2", "x = \u00bd mx", "why?", "how??", "E = mc\u00b2", "x = a\u03bb / x\u00b2"]
    rnd.shuffle(formulas)
    slots = [(70, 190), (W - 300, 170), (90, 830), (W - 290, 850)]  # fixed corners never collide
    for (x, y), formula in zip(slots, formulas):
        d.text((x + rnd.randint(-20, 20), y + rnd.randint(-40, 40)), formula, font=f, fill=(150, 175, 205, 45))
    return img


def dust(d, t, seed):
    rnd = random.Random(seed)
    for _ in range(40):
        depth = rnd.uniform(0.3, 1.0)
        x = (rnd.uniform(0, W) + t * 34 * depth) % W
        y = (rnd.uniform(0, H) - t * 18 * depth) % H
        d.ellipse([x, y, x + 5 * depth, y + 5 * depth], fill=(220, 232, 250, int(90 * depth)))


def speed_lines(d, cx, cy, t, color):
    rnd = random.Random(int(t * 15))
    for _ in range(46):
        a = rnd.uniform(0, math.tau)
        r0 = rnd.uniform(430, 700)
        r1 = r0 + rnd.uniform(200, 700)
        d.line([(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))],
               fill=color + (110,), width=rnd.randint(3, 10))


def chalk_line(d, points, color, width, t, seed=0):
    rnd = random.Random(seed + int(t * 8) % 3)
    d.line([(x + rnd.uniform(-3, 3), y + rnd.uniform(-3, 3)) for x, y in points], fill=color + (255,),
           width=width, joint="curve")


def chalk_arrow(d, x0, y0, x1, y1, p, t, color=config.YELLOW):
    if p <= 0:
        return
    p = ease(p)
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2 - 55
    pts = [((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1,
            (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1) for u in (i / 14 * p for i in range(15))]
    chalk_line(d, pts, color, 8, t)
    if p > 0.9:
        angle = math.atan2(pts[-1][1] - pts[-3][1], pts[-1][0] - pts[-3][0])
        for side in (2.6, -2.6):
            x, y = pts[-1]
            chalk_line(d, [(x, y), (x + 34 * math.cos(angle + side), y + 34 * math.sin(angle + side))], color, 8, t)


def speech(img, d, text, cx, cy, t, delay, tail_x, width=520):
    p = (t - delay) / 0.3
    if not text or p <= 0:
        return
    sprite = text_sprite(text, 54, config.CHALK, width, 3)
    s = back(p)
    w, h = (sprite.width + 60) * s / 2, (sprite.height + 30) * s / 2
    d.rounded_rectangle([cx - w, cy - h, cx + w, cy + h], radius=44, fill=(24, 38, 62, 245),
                        outline=config.CHALK + (255,), width=6)
    d.polygon([(cx - 26, cy + h - 3), (cx + 26, cy + h - 3), (tail_x, cy + h + 62)], fill=(24, 38, 62, 255),
              outline=config.CHALK + (255,))
    paste(img, sprite, cx, cy, s)


def hud(img, now, total, chapters):
    d = ImageDraw.Draw(img, "RGBA")
    current = max((i for i, (start, _) in enumerate(chapters) if now >= start), default=0)
    paste(img, text_sprite(config.CHANNEL_NAME, 38, config.YELLOW, 700, 1), 220, 52)
    name = text_sprite(chapters[current][1], 38, config.CHALK, 620, 1)
    img.paste(name, (W - name.width - 40, 26), name)
    x = 40 + (W - 80) * clamp(now / total)
    d.line([(40, 12), (W - 40, 12)], fill=(150, 175, 205, 90), width=6)
    d.line([(40, 12), (x, 12)], fill=config.YELLOW + (255,), width=8)
    d.ellipse([x - 11, 1, x + 11, 23], fill=config.YELLOW + (255,))


# ------------------------------------------------------------------ shots
def _icons(shot, n):
    values = [v for v in shot.get("icons", []) if v] or ["question"]
    return [values[i % len(values)] for i in range(n)]


def _label(shot, i):
    labels = shot.get("labels", [])
    return labels[i] if i < len(labels) else ""


def _flip_side(shot):
    return "left" if shot["index"] % 2 else "right"


def _other(side, x):
    """x is designed for Hugh on the right; mirror it when he is on the left."""
    return x if side == "right" else W - x


def shot_host(img, d, shot, t):
    side = _flip_side(shot)
    say(img, shot.get("big", ""), _other(side, 620), 300, 150, config.CHALK, t, 0.05, 1050, 3,
        -3 if side == "right" else 3)
    for i, name in enumerate(shot.get("icons", [])[:2]):
        draw_icon(img, name, _other(side, 380 + i * 430), 690, 290, t, 0.35 + i * 0.25,
                  config.PALETTE[i], 10, i)
    hugh(img, shot, t, side, 920)


def shot_talk(img, d, shot, t):
    side = _flip_side(shot)
    names = [v for v in shot.get("icons", []) if v][:3] or ["question"]
    n = len(names)
    span = 1040 / n
    say(img, shot.get("big", ""), _other(side, 640), 210, 110, config.YELLOW, t, 0.05, 1150, 2)
    for i, name in enumerate(names):
        x = _other(side, 60 + span * (i + 0.5))
        size = min(360, int(span * 0.8))
        draw_icon(img, name, x, 540, size, t, 0.2 + i * 0.45, config.PALETTE[i % 4], 9, i)
        say(img, _label(shot, i), x, 540 + size * 0.68, 56, config.CHALK, t, 0.6 + i * 0.45, int(span) - 30, 2)
    hugh(img, shot, t, side, 790)


def shot_board(img, d, shot, t):
    p = back(t / 0.4)
    cx, cy = 660, 520
    w, h = 580 * p, 350 * p
    d.rounded_rectangle([cx - w - 20, cy - h - 20, cx + w + 20, cy + h + 20], radius=18, fill=(112, 76, 48, 255))
    d.rectangle([cx - w, cy - h, cx + w, cy + h], fill=(44, 76, 66, 255))
    say(img, shot.get("big", ""), cx, 255, 96, config.CHALK, t, 0.25, 1050, 1)
    draw_icon(img, _icons(shot, 1)[0], 340, 560, 340, t, 0.45, config.CHALK, 3)
    for i, label in enumerate(shot.get("labels", [])[:3]):
        y = 420 + i * 150
        chalk_arrow(d, 570, y + 40, 660, y + 10, (t - 0.8 - i * 0.6) / 0.3, t)
        say(img, label, 930, y, 68, config.PALETTE[i % 4], t, 1.0 + i * 0.6, 500, 2)
    hugh(img, shot, t, "right", 820, "teaching")


def shot_you(img, d, shot, t):
    """A little comic scene starring the viewer."""
    mood = shot.get("mood") or "confused"
    side = _flip_side(shot)
    say(img, shot.get("big", ""), _other(side, 700), 190, 104, config.YELLOW, t, 0.05, 1200, 2)
    walk = ease(t / 0.8)
    you_x = _other(side, -200 + 620 * walk)
    d.line([(_other(side, 120), 915), (_other(side, 1340), 915)], fill=(190, 205, 230, 140), width=5)
    draw_you(img, mood, you_x, 680, 430, t)
    speech(img, d, shot.get("bubble", ""), _other(side, 700), 380, t, 0.8, _other(side, 500))
    for i, name in enumerate(shot.get("icons", [])[:2]):
        draw_icon(img, name, _other(side, 920 + i * 290), 690 - i * 60, 250, t, 0.5 + i * 0.4,
                  config.PALETTE[(i + 1) % 4], 16, i)
    hugh(img, shot, t, side, 690)


def shot_myth(img, d, shot, t):
    side = _flip_side(shot)
    cx = _other(side, 650)
    say(img, "COMMON GUESS:", cx, 190, 76, config.YELLOW, t, 0.0, 900, 1)
    draw_icon(img, _icons(shot, 1)[0], cx, 500, 420, t, 0.1)
    say(img, shot.get("big", ""), cx, 800, 90, config.CHALK, t, 0.3, 1100, 2)
    stamp = (t - 1.25) / 0.2
    if stamp > 0:
        scale = 2.4 - 1.4 * ease(stamp)
        paste(img, doodles.icon("cross", 520, config.RED, int(t * 8) % 3), cx, 500, scale)
        paste(img, text_sprite("NOPE!", 210, config.RED, 900, 1), cx, 520, scale, 14)
    hugh(img, shot, t, side, 780)


def shot_twist(img, d, shot, t):
    speed_lines(d, CX, H // 2, t, config.YELLOW)
    say(img, shot.get("big", "") or "PLOT TWIST!", 640, 370, 190, config.YELLOW, t, 0.05, 1050, 3,
        -6 + 2 * math.sin(t * 9))
    for i, name in enumerate(shot.get("icons", [])[:2]):
        draw_icon(img, name, 330 + i * 460, 750, 260, t, 0.35 + i * 0.2, config.PALETTE[i + 1], 14, i)
    hugh(img, shot, t, "right", 990, "mindblown")


def shot_chain(img, d, shot, t):
    names = [v for v in shot.get("icons", []) if v][:4]
    if len(names) < 2:
        names = _icons(shot, 3)
    n = len(names)
    say(img, shot.get("big", ""), CX, 180, 100, config.YELLOW, t, 0.05, 1600, 1)
    step = min(1.1, shot["duration"] * 0.6 / n)
    xs = [270 + (1140 / max(1, n - 1)) * i for i in range(n)]
    for i, name in enumerate(names):
        y = 480 + (90 if i % 2 else -30)
        size = 250 if n > 3 else 290
        draw_icon(img, name, xs[i], y, size, t, 0.15 + i * step, config.PALETTE[i % 4], 8, i)
        say(img, _label(shot, i), xs[i], y + size * 0.72, 52, config.CHALK, t, 0.5 + i * step, 290, 2)
        if i < n - 1:
            ny = 480 + (90 if (i + 1) % 2 else -30)
            chalk_arrow(d, xs[i] + size * 0.5, y, xs[i + 1] - size * 0.5, ny, (t - 0.55 - i * step) / 0.35, t)
    # Hugh peeks up from the corner
    sprite = pose_sprite(shot["pose"] if shot["pose"] != "explain" else "excited", "open", 430, False)
    img.paste(sprite, (W - sprite.width + 30, H - int(330 * back((t - 0.3) / 0.5))), sprite)


def shot_zoom(img, d, shot, t):
    side = _flip_side(shot)
    cx = _other(side, 660)
    p = ease(t / max(1.0, shot["duration"]))
    for k in range(4):
        r = (140 + k * 150 + t * 190) % 620 + 90
        d.ellipse([cx - r, 520 - r, cx + r, 520 + r], outline=(190, 210, 240, int(110 * (1 - r / 720))), width=6)
    draw_icon(img, _icons(shot, 1)[0], cx, 520, 460, t, 0.0, config.CYAN, 6, 0, 0.75 + 0.6 * p)
    say(img, shot.get("big", ""), cx, 185, 108, config.YELLOW, t, 0.2, 1100, 2)
    for i, label in enumerate(shot.get("labels", [])[:2]):
        say(img, label, cx + (-300 if i == 0 else 300), 790 + i * 60, 66, config.CHALK, t, 0.9 + i * 0.7, 480, 2,
            5 if i else -5)
    hugh(img, shot, t, side, 720)


def shot_number(img, d, shot, t):
    side = _flip_side(shot)
    cx = _other(side, 640)
    raw = shot.get("number") or shot.get("big") or "?"
    p = ease((t - 0.1) / 1.2)
    plain = raw.replace(",", "")
    shown = raw
    if plain.isdecimal() and not (len(plain) == 4 and plain[:2] in ("18", "19", "20")):
        shown = f"{int(int(plain) * p):,}" if p < 1 else raw
    paste(img, text_sprite(shown, 320, config.YELLOW, 1150, 1), cx, 430, 1 + 0.05 * math.sin(t * 6) * (p >= 1))
    caption = shot.get("big", "") if shot.get("number") else _label(shot, 0)
    say(img, caption, cx, 670, 90, config.CHALK, t, 0.6, 1100, 2)
    for i, name in enumerate(shot.get("icons", [])[:2]):
        draw_icon(img, name, cx + (-430 if i == 0 else 430), 830, 190, t, 0.8 + i * 0.2, config.PALETTE[i], 14, i)
    hugh(img, shot, t, side, 780)


def shot_versus(img, d, shot, t):
    a, b = _icons(shot, 2)
    say(img, shot.get("big", ""), CX, 170, 100, config.CHALK, t, 0.0, 1500, 1)
    for i, (name, color) in enumerate(((a, config.CYAN), (b, config.RED))):
        x = 420 if i == 0 else 1500
        slide = (1 - back(t / 0.5)) * (-700 if i == 0 else 700)
        draw_icon(img, name, x + slide, 500, 420, t, 0.1, color, 14, i * 1.7)
        say(img, _label(shot, i), x + slide, 800, 78, color, t, 0.45, 640, 2)
    say(img, "VS", CX, 390, 190, config.YELLOW, t, 0.55, 300, 1, 8 * math.sin(t * 5))
    sprite = pose_sprite("thinking", "open", 520, False)
    img.paste(sprite, (CX - sprite.width // 2, H - int(420 * back((t - 0.4) / 0.5))), sprite)


def shot_list(img, d, shot, t):
    side = _flip_side(shot)
    cx = _other(side, 660)
    say(img, shot.get("big", "") or "SO, IN SHORT:", cx, 190, 100, config.YELLOW, t, 0.0, 1100, 1)
    labels = [x for x in shot.get("labels", []) if x][:3] or [shot.get("big", "")]
    step = min(1.0, shot["duration"] * 0.6 / len(labels))
    for i, label in enumerate(labels):
        y = 390 + i * 200
        draw_icon(img, _icons(shot, 3)[i], cx - 470, y, 150, t, 0.2 + i * step, config.PALETTE[i], 5, i)
        say(img, label, cx + 80, y, 80, config.CHALK, t, 0.35 + i * step, 820, 2)
        draw_icon(img, "check", cx + 540, y, 100, t, 0.7 + i * step, config.GREEN, 0)
    hugh(img, shot, t, side, 780)


SHOTS = {"host": shot_host, "talk": shot_talk, "board": shot_board, "you": shot_you, "myth": shot_myth,
         "twist": shot_twist, "chain": shot_chain, "zoom": shot_zoom, "number": shot_number,
         "versus": shot_versus, "list": shot_list}


# ------------------------------------------------------------------ composition
def camera(img, zoom, dx=0.0, dy=0.0, fx=CX, fy=H / 2):
    if zoom <= 1.001 and not dx and not dy:
        return img
    zoom = max(zoom, 1.0 + 2 * max(abs(dx) / W, abs(dy) / H))
    w, h = W / zoom, H / zoom
    x = clamp(fx - w / 2 + dx, 0, W - w)
    y = clamp(fy - h / 2 + dy, 0, H - h)
    return img.transform((W, H), Image.Transform.EXTENT, (x, y, x + w, y + h), Image.Resampling.BILINEAR)


def shot_frame(shot, t):
    img = board(shot["index"] % 4).copy()
    d = ImageDraw.Draw(img, "RGBA")
    dust(d, shot["start"] + t, 5)
    SHOTS[shot["type"]](img, d, shot, t)
    # camera: a punch on the cut, a slow push afterwards, shakes on dramatic moments
    zoom = 1.0 + 0.07 * (1 - ease(t / 0.22)) + 0.025 * clamp(t / max(shot["duration"], 0.1))
    dx = dy = 0.0
    hit = {"twist": 0.0, "myth": 1.25}.get(shot["type"])
    if hit is not None and hit <= t < hit + 0.45:
        power = 26 * (1 - (t - hit) / 0.45)
        dx, dy = power * math.sin(t * 90), power * math.cos(t * 77)
    elif shot["type"] == "chain":
        zoom += 0.05
        dx = -20 + 40 * ease(t / max(shot["duration"], 0.1))
    return camera(img, zoom, dx, dy)


def transition(old, new, p, style):
    p = ease(p)
    if style == 0:  # whip pan
        out = Image.new("RGB", (W, H))
        out.paste(old, (-int(W * p), 0))
        out.paste(new, (W - int(W * p), 0))
        return out
    if style == 1:  # duster wipe
        out = old.copy()
        edge = int((W + 300) * p)
        mask = Image.new("L", (W, H), 0)
        ImageDraw.Draw(mask).polygon([(0, 0), (edge, 0), (edge - 300, H), (0, H)], fill=255)
        out.paste(new, (0, 0), mask)
        ImageDraw.Draw(out).line([(edge, 0), (edge - 300, H)], fill=config.CHALK, width=26)
        return out
    out = old.copy()  # circle pop
    mask = Image.new("L", (W, H), 0)
    r = int(1120 * p)
    ImageDraw.Draw(mask).ellipse([CX - r, H // 2 - r, CX + r, H // 2 + r], fill=255)
    out.paste(new, (0, 0), mask)
    return out


def render_segment(job: dict) -> str:
    shot, previous = job["shot"], job["previous"]
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-vf", f"setpts=PTS+{shot['frame_start'] / FPS:.6f}/TB,ass=subs.ass:fontsdir=.,setpts=PTS-STARTPTS",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
           "-threads", "2", "-video_track_timescale", "15360", job["name"]]
    process = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=job["workdir"])  # relative paths: no escaping
    use_transition = previous is not None and shot["transition"] is not None
    old = shot_frame(previous, previous["duration"]) if use_transition else None
    try:
        for f in range(shot["frames"]):
            t = f / FPS
            frame = shot_frame(shot, t)
            if old is not None and f < config.TRANSITION_FRAMES:
                frame = transition(old, frame, (f + 1) / config.TRANSITION_FRAMES, shot["transition"])
            hud(frame, shot["start"] + t, job["total"], job["chapters"])
            process.stdin.write(frame.tobytes())
    except BrokenPipeError:
        pass
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError(f"ffmpeg failed while rendering {job['name']}")
    return job["name"]


def render_video(shots: list, chapters: list, total: float, workdir) -> str:
    jobs = [{"shot": s, "previous": shots[i - 1] if i else None, "name": f"seg_{i:03d}.mp4",
             "workdir": str(workdir), "chapters": chapters, "total": total} for i, s in enumerate(shots)]
    workers = max(1, cpu_count())
    print(f"Rendering {len(shots)} shots, {sum(s['frames'] for s in shots)} frames on {workers} workers")
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for n, _ in enumerate(pool.map(render_segment, jobs), 1):
            if n % 20 == 0 or n == len(jobs):
                print(f"  rendered {n}/{len(jobs)}", flush=True)
    (workdir / "list.txt").write_text("".join(f"file '{j['name']}'\n" for j in jobs))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt",
                    "-c", "copy", "video.mp4"], cwd=workdir, check=True)
    return str(workdir / "video.mp4")
