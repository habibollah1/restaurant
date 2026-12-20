from PIL import Image, ImageEnhance, ImageFilter
import os

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SRC, "finals")
os.makedirs(OUT, exist_ok=True)
W, H = 1600, 716


def polish(im):
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = ImageEnhance.Color(im).enhance(1.05)
    im = ImageEnhance.Sharpness(im).enhance(1.18)
    return im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=80, threshold=2))


def save_crop(src_name, box, dest_name):
    im = Image.open(os.path.join(SRC, src_name)).convert("RGB")
    crop = im.crop(box)
    crop = crop.resize((W, H), Image.Resampling.LANCZOS)
    crop = polish(crop)
    path = os.path.join(OUT, dest_name)
    crop.save(path, "JPEG", quality=90, optimize=True)
    print(dest_name, im.size, box, os.path.getsize(path))


# Lemonade: glass + lemons fill a landscape card
save_crop("lemon-18187120-hi.jpg", (40, 430, 40 + int(1070 * W / H), 430 + 1070), "lemonade-a.jpg")
save_crop("lemon-18187120-hi.jpg", (0, 500, int(980 * W / H), 500 + 980), "lemonade-b.jpg")
save_crop("lemon-18187120-hi.jpg", (80, 380, 80 + int(1120 * W / H), 380 + 1120), "lemonade-c.jpg")

# Cola studio pour
save_crop("cola-16404143.jpg", (80, 620, 80 + int(980 * W / H), 620 + 980), "cola-a.jpg")
save_crop("cola-16404143.jpg", (40, 780, 40 + int(900 * W / H), 780 + 900), "cola-b.jpg")
save_crop("cola-8880727-hi.jpg", (180, 820, 180 + int(980 * W / H), 820 + 980), "cola-c.jpg")
save_crop("cola-8879611.jpg", (0, 980, 1800, 980 + int(1800 * H / W)), "cola-d.jpg")

# Doogh zoom crops so the glass fills the card
save_crop("lassi-full.jpg", (620, 250, 620 + int(620 * W / H), 250 + 620), "doogh-a.jpg")
save_crop("lassi-full.jpg", (560, 180, 560 + int(780 * W / H), 180 + 780), "doogh-b.jpg")
save_crop("lassi-full.jpg", (700, 300, 700 + int(520 * W / H), 300 + 520), "doogh-c.jpg")
save_crop("lassi-full.jpg", (500, 80, 500 + int(900 * W / H), 80 + 900), "doogh-d.jpg")

# Mirza: red eggplant-tomato dip filling the card
save_crop("dips-15108363-full.jpg", (520, 40, 520 + int(780 * W / H), 40 + 780), "mirza-a.jpg")
save_crop("dips-15108363-full.jpg", (430, 0, 430 + int(860 * W / H), 860), "mirza-b.jpg")
save_crop("dips-15108363-full.jpg", (600, 80, 600 + int(700 * W / H), 80 + 700), "mirza-c.jpg")
save_crop("wiki-mirza-ru.jpg", (0, 280, 1280, 280 + int(1280 * H / W)), "mirza-d.jpg")
