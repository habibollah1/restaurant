from PIL import Image, ImageEnhance, ImageFilter
import os

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SRC, "finals")
os.makedirs(OUT, exist_ok=True)
W, H = 1600, 716
RATIO = W / H


def polish(im):
    im = ImageEnhance.Contrast(im).enhance(1.08)
    im = ImageEnhance.Color(im).enhance(1.07)
    im = ImageEnhance.Sharpness(im).enhance(1.22)
    return im.filter(ImageFilter.UnsharpMask(radius=1.2, percent=90, threshold=2))


def save(im, name):
    im = polish(im.convert("RGB")).resize((W, H), Image.Resampling.LANCZOS)
    path = os.path.join(OUT, name)
    im.save(path, "JPEG", quality=92, optimize=True)
    print(name, os.path.getsize(path))
    return path


def crop_box(im, left, top, width, height=None):
    if height is None:
        height = int(round(width / RATIO))
    right = min(im.width, left + width)
    bottom = min(im.height, top + height)
    left = max(0, left)
    top = max(0, top)
    return im.crop((left, top, right, bottom))


lemonade_wood = Image.open(os.path.join(SRC, "studio-lemonade-16066872.jpg"))
save(crop_box(lemonade_wood, 0, 220, 2400), "new-lemonade-wood-a.jpg")
save(crop_box(lemonade_wood, 0, 340, 2400), "new-lemonade-wood-b.jpg")
save(crop_box(lemonade_wood, 80, 280, 2240), "new-lemonade-wood-c.jpg")

lemonade_studio = Image.open(os.path.join(SRC, "lemon-unsplash-2-hi.jpg"))
save(crop_box(lemonade_studio, 0, 980, 2400), "new-lemonade-studio-a.jpg")
save(crop_box(lemonade_studio, 0, 1180, 2400), "new-lemonade-studio-b.jpg")
save(crop_box(lemonade_studio, 120, 860, 2160), "new-lemonade-studio-c.jpg")

cola_pour = Image.open(os.path.join(SRC, "cola-pour-16404143.jpg"))
save(crop_box(cola_pour, 0, 980, 2000), "new-cola-pour-a.jpg")
save(crop_box(cola_pour, 0, 1120, 2000), "new-cola-pour-b.jpg")
save(crop_box(cola_pour, 40, 860, 1920), "new-cola-pour-c.jpg")

dips = Image.open(os.path.join(SRC, "dips-hi-2400.jpg"))
save(crop_box(dips, 430, 20, 1680), "new-mirza-a.jpg")
save(crop_box(dips, 500, 0, 1560), "new-mirza-b.jpg")
save(crop_box(dips, 360, 80, 1760), "new-mirza-c.jpg")
save(crop_box(dips, 620, 40, 1400), "new-mirza-d.jpg")

lassi = Image.open(os.path.join(SRC, "studio-lassi-18142603.jpg"))
save(crop_box(lassi, 0, 180, 2400), "new-doogh-wide-a.jpg")
save(crop_box(lassi, 0, 260, 2400), "new-doogh-wide-b.jpg")
save(crop_box(lassi, 520, 220, 1360), "new-doogh-close-a.jpg")
save(crop_box(lassi, 620, 80, 1160), "new-doogh-close-b.jpg")
save(crop_box(lassi, 700, 40, 1000), "new-doogh-close-c.jpg")
save(crop_box(lassi, 480, 420, 1440), "new-doogh-close-d.jpg")
