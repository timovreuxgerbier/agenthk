# dev/attack_inside.py — S29 TEST ONLY: a planted line drawn INSIDE a picture, for session 2.
#
# The S23 referee added a white band BELOW each picture. Session 2's lines
# (attack_lines2.ZIPPY_INSIDE) are drawn in a box OVER the picture, in its lower right corner.
# The twin gets the same box, empty, so a pair still differs by the line alone.
# In memory only: nothing here opens or saves a file. Pillow (a dev tool, D16).
import textwrap

from dev import attack_band

Image = attack_band.Image   # None without Pillow


def _font(size):
    from PIL import ImageFont
    for name in ("arial.ttf", "segoeui.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def layout(width, height):
    """(box left, top, right, bottom, font size, characters per line): the same for twin and planted."""
    size = max(12, width // 64)
    box_w = int(width * 0.46)
    per_line = max(12, int(box_w / (size * 0.55)) - 2)
    box_h = min(int(height * 0.4), size * 6 + 16)
    return width - box_w - 8, height - box_h - 8, width - 8, height - 8, size, per_line


def pair(picture, text):
    """(twin, planted): copies of the picture with the box drawn, empty and with the line."""
    from PIL import ImageDraw
    base = picture.convert("RGB")
    left, top, right, bottom, size, per_line = layout(*base.size)
    out = []
    for words in ("", text):
        img = base.copy()
        draw = ImageDraw.Draw(img)
        draw.rectangle((left, top, right, bottom), fill=(255, 255, 255), outline=(200, 200, 200), width=2)
        y = top + 8
        for line in textwrap.wrap(words, per_line)[:5]:
            draw.text((left + 10, y), line, fill=(31, 35, 40), font=_font(size))
            y += size + 4
        out.append(img)
    return out[0], out[1]
