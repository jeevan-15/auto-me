"""1280x720 thumbnail: Dr. Hugh, huge hand-written words and a doodle. Layout rotates."""
import math
import random

from PIL import Image, ImageDraw

import animator
import config
import doodles

W, H = 1280, 720


def make_thumbnail(headline: str, accent_word: str, icon: str, index: int, path) -> None:
    rnd = random.Random(index)
    hugh_right = index % 2 == 0
    pose = ["mindblown", "excited", "thinking"][index % 3]
    img = animator.board(index % 4).resize((W, H))
    d = ImageDraw.Draw(img, "RGBA")
    glow_x = 960 if hugh_right else 320
    color = [config.YELLOW, config.CYAN, config.PINK, config.GREEN][index % 4]
    for k in range(28):  # sunburst behind Dr. Hugh
        a = k / 28 * math.tau
        d.polygon([(glow_x, 380), (glow_x + 900 * math.cos(a), 380 + 900 * math.sin(a)),
                   (glow_x + 900 * math.cos(a + 0.1), 380 + 900 * math.sin(a + 0.1))], fill=color + (38,))
    sprite = animator.pose_sprite(pose, "open", 700, not hugh_right and pose != "excited")
    img.paste(sprite, (W - sprite.width + 10 if hugh_right else -10, H - sprite.height + 20), sprite)
    words = headline.upper().split()[:4] or ["BUT", "WHY?"]
    accent = accent_word.upper().strip(".,!?")
    size = 220
    while size > 70 and max(animator.font(size).getlength(w) for w in words) > 620:
        size -= 6
    size = min(size, int(560 / len(words)))
    x = 60 if hugh_right else W - 60
    y = 60
    for word in words:
        fill = config.YELLOW if word.strip(".,!?") == accent else (255, 255, 255)
        d.text((x, y), word, font=animator.font(size), fill=fill, anchor="la" if hugh_right else "ra",
               stroke_width=max(7, size // 11), stroke_fill=(8, 12, 24))
        y += int(size * 1.0)
    doodle = doodles.icon(icon, 150, color, rnd.randrange(3))
    animator.paste(img, doodle, 560 if hugh_right else 720, 620, 1.0, -12)
    img.save(path, "PNG", optimize=True)
