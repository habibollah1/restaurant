import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

src_dir = r"e:\restaurant\frontend\src\assets\photos\_candidates"
out_dir = os.path.join(src_dir, "finals")
os.makedirs(out_dir, exist_ok=True)

W, H = 1600, 716
CREAM = (246, 239, 228)


def grabcut_rgba(path, rect_ratio, max_side=1100, iterations=6):
    bgr = cv2.imread(path)
    h, w = bgr.shape[:2]
    scale = min(1.0, max_side / max(h, w))
    small = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    sh, sw = small.shape[:2]
    x, y, rw, rh = rect_ratio
    rect = (
        max(1, int(sw * x)),
        max(1, int(sh * y)),
        max(2, int(sw * rw)),
        max(2, int(sh * rh)),
    )
    mask = np.zeros((sh, sw), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(small, mask, rect, bgd, fgd, iterations, cv2.GC_INIT_WITH_RECT)
    keep = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype("uint8")
    keep = cv2.resize(keep, (w, h), interpolation=cv2.INTER_LINEAR)
    keep = cv2.GaussianBlur(keep, (7, 7), 0)
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = keep
    return Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA))


def studio_canvas(bg=CREAM):
    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    for y in range(H):
        t = y / H
        shade = int(10 * t)
        color = (bg[0] - shade, bg[1] - shade, bg[2] - shade)
        draw.line([(0, y), (W, y)], fill=color)
    return canvas


def place(subject, bg=CREAM, height_ratio=0.88):
    subject = subject.convert("RGBA")
    bbox = subject.getbbox()
    if bbox:
        subject = subject.crop(bbox)
    target_h = int(H * height_ratio)
    scale = target_h / subject.height
    nw, nh = max(1, int(subject.width * scale)), max(1, int(subject.height * scale))
    subject = subject.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = studio_canvas(bg)
    x = (W - nw) // 2
    y = (H - nh) // 2 + 6

    shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.ellipse((x + nw * 0.18, y + nh - 18, x + nw * 0.82, y + nh + 10), fill=(80, 60, 40, 55))
    shadow = shadow.filter(ImageFilter.GaussianBlur(radius=8))
    canvas = Image.alpha_composite(canvas.convert("RGBA"), shadow).convert("RGB")
    canvas.paste(subject, (x, y), subject)
    canvas = ImageEnhance.Sharpness(canvas).enhance(1.1)
    return canvas


def cover_crop(path, box=None, focus_y=0.45):
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(box)
    target = W / H
    w, h = im.size
    if w / h > target:
        nw = int(h * target)
        left = (w - nw) // 2
        im = im.crop((left, 0, left + nw, h))
    else:
        nh = int(w / target)
        top = int((h - nh) * focus_y)
        top = max(0, min(top, h - nh))
        im = im.crop((0, top, w, top + nh))
    im = im.resize((W, H), Image.Resampling.LANCZOS)
    im = ImageEnhance.Sharpness(im).enhance(1.12)
    im = ImageEnhance.Contrast(im).enhance(1.04)
    return im


# Drinks
doogh = grabcut_rgba(os.path.join(src_dir, "doogh-hi-18142603.jpg"), (0.36, 0.01, 0.32, 0.98))
lemonade = grabcut_rgba(os.path.join(src_dir, "lemon-unsplash-2-hi.jpg"), (0.30, 0.06, 0.42, 0.82))
cola = grabcut_rgba(os.path.join(src_dir, "cola-hi-8879617.jpg"), (0.26, 0.26, 0.50, 0.72))

doogh.save(os.path.join(out_dir, "doogh-cut.png"))
lemonade.save(os.path.join(out_dir, "lemonade-cut.png"))
cola.save(os.path.join(out_dir, "cola-cut.png"))

place(doogh).save(os.path.join(out_dir, "doogh.jpg"), "JPEG", quality=92, optimize=True)
place(lemonade).save(os.path.join(out_dir, "lemonade.jpg"), "JPEG", quality=92, optimize=True)
place(cola).save(os.path.join(out_dir, "cola.jpg"), "JPEG", quality=92, optimize=True)

# Lemonade backup: already-landscape studio glass
cover_crop(os.path.join(src_dir, "lemon-hi-4021976.jpg"), focus_y=0.42).save(
    os.path.join(out_dir, "lemonade-studio.jpg"), "JPEG", quality=92, optimize=True
)

# Mirza: plated studio-style crop with eggplant and tomato visible
cover_crop(
    os.path.join(src_dir, "dips-15108363-hi.jpg"),
    box=(40, 0, 1760, 1200),
    focus_y=0.22,
).save(os.path.join(out_dir, "mirza-ghasemi.jpg"), "JPEG", quality=92, optimize=True)

print("done")
for name in ["doogh.jpg", "lemonade.jpg", "cola.jpg", "lemonade-studio.jpg", "mirza-ghasemi.jpg"]:
    p = os.path.join(out_dir, name)
    print(name, os.path.getsize(p))
