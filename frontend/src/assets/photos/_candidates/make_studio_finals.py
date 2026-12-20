from PIL import Image, ImageEnhance, ImageFilter, ImageDraw
import os

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SRC, "finals")
os.makedirs(OUT, exist_ok=True)
W, H = 1600, 716
RATIO = W / H


def polish(im):
    im = ImageEnhance.Contrast(im).enhance(1.07)
    im = ImageEnhance.Color(im).enhance(1.06)
    im = ImageEnhance.Sharpness(im).enhance(1.2)
    return im.filter(ImageFilter.UnsharpMask(radius=1.15, percent=85, threshold=2))


def save(im, name):
    im = polish(im.convert("RGB")).resize((W, H), Image.Resampling.LANCZOS)
    path = os.path.join(OUT, name)
    im.save(path, "JPEG", quality=91, optimize=True)
    print(name, os.path.getsize(path))
    return path


def crop_ratio(im, left, top, width):
    height = int(round(width / RATIO))
    right = left + width
    bottom = top + height
    left = max(0, left)
    top = max(0, top)
    right = min(im.width, right)
    bottom = min(im.height, bottom)
    return im.crop((left, top, right, bottom))


def extend_sides(im, bg_sample_box):
    """Scale image to card height and extend studio background on the sides."""
    im = im.convert("RGB")
    scale = H / im.height
    nw, nh = max(1, int(im.width * scale)), H
    subject = im.resize((nw, nh), Image.Resampling.LANCZOS)
    if nw >= W:
        left = (nw - W) // 2
        return subject.crop((left, 0, left + W, H))

    sample = im.crop(bg_sample_box).resize((W, H), Image.Resampling.LANCZOS)
    canvas = sample.copy()
    x = (W - nw) // 2
    canvas.paste(subject, (x, 0))
    return canvas


lemonade = Image.open(os.path.join(SRC, "studio-lemonade-16066872.jpg"))
save(crop_ratio(lemonade, 0, 250, 2400), "pick-lemonade-a.jpg")
save(crop_ratio(lemonade, 0, 360, 2400), "pick-lemonade-b.jpg")
save(crop_ratio(lemonade, 40, 300, 2280), "pick-lemonade-c.jpg")

cola_pour = Image.open(os.path.join(SRC, "cola-pour-16404143.jpg"))
save(crop_ratio(cola_pour, 0, 980, 2000), "pick-cola-a.jpg")
save(crop_ratio(cola_pour, 0, 1120, 2000), "pick-cola-b.jpg")
save(crop_ratio(cola_pour, 80, 860, 1840), "pick-cola-c.jpg")

cola_bottles = Image.open(os.path.join(SRC, "studio-cola-4113634.jpg"))
save(crop_ratio(cola_bottles, 0, 1680, 2400), "pick-cola-d.jpg")
save(crop_ratio(cola_bottles, 80, 1500, 2240), "pick-cola-e.jpg")

lassi = Image.open(os.path.join(SRC, "studio-lassi-18142603.jpg"))
# Keep the full glass, fill the wide card with the original studio backdrop.
glass = lassi.crop((820, 40, 1580, 1560))
save(extend_sides(glass, (40, 40, 420, 1500)), "pick-doogh-a.jpg")
glass_b = lassi.crop((760, 20, 1660, 1580))
save(extend_sides(glass_b, (40, 80, 500, 1500)), "pick-doogh-b.jpg")
# Wider crop that still keeps mint and base, then cover-fit.
save(crop_ratio(lassi, 420, 250, 1560), "pick-doogh-c.jpg")

dips = Image.open(os.path.join(SRC, "dips-hi-2400.jpg"))
save(crop_ratio(dips, 430, 40, 1680), "pick-mirza-a.jpg")
save(crop_ratio(dips, 520, 0, 1560), "pick-mirza-b.jpg")
save(crop_ratio(dips, 280, 80, 1840), "pick-mirza-c.jpg")

mirza_ru = Image.open(os.path.join(SRC, "wiki-mirza-ru.jpg"))
save(crop_ratio(mirza_ru, 0, 220, 1280), "pick-mirza-d.jpg")
