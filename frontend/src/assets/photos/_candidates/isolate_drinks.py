import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

src_dir = r"e:\restaurant\frontend\src\assets\photos\_candidates"
out_dir = os.path.join(src_dir, "finals")
os.makedirs(out_dir, exist_ok=True)

W, H = 1600, 716
CREAM = (245, 238, 226)


def grabcut_rgba(path, rect_ratio, iterations=5):
    bgr = cv2.imread(path)
    if bgr is None:
        raise RuntimeError(f"cannot read {path}")
    h, w = bgr.shape[:2]
    x, y, rw, rh = rect_ratio
    rect = (int(w * x), int(h * y), int(w * rw), int(h * rh))
    mask = np.zeros((h, w), np.uint8)
    bgd = np.zeros((1, 65), np.float64)
    fgd = np.zeros((1, 65), np.float64)
    cv2.grabCut(bgr, mask, rect, bgd, fgd, iterations, cv2.GC_INIT_WITH_RECT)
    keep = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype("uint8")
    keep = cv2.medianBlur(keep, 5)
    keep = cv2.GaussianBlur(keep, (5, 5), 0)
    rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
    rgba[:, :, 3] = keep
    return Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA))


def place_on_studio(subject, bg=CREAM, height_ratio=0.90, x_shift=0):
    subject = subject.convert("RGBA")
    bbox = subject.getbbox()
    if bbox:
        subject = subject.crop(bbox)
    target_h = int(H * height_ratio)
    scale = target_h / subject.height
    nw, nh = max(1, int(subject.width * scale)), max(1, int(subject.height * scale))
    subject = subject.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (W, H), bg)
    # subtle studio gradient
    overlay = Image.new("RGB", (W, H), bg)
    px = overlay.load()
    for y in range(H):
        shade = int(8 * (y / H))
        color = (max(0, bg[0] - shade), max(0, bg[1] - shade), max(0, bg[2] - shade))
        for x in range(W):
            px[x, y] = color
    canvas = overlay

    x = (W - nw) // 2 + x_shift
    y = (H - nh) // 2 + 8
    canvas.paste(subject, (x, y), subject)
    canvas = ImageEnhance.Sharpness(canvas).enhance(1.12)
    canvas = canvas.filter(ImageFilter.UnsharpMask(radius=1.0, percent=60, threshold=2))
    return canvas


jobs = [
    (
        "doogh-cut.png",
        "doogh-hi-18142603.jpg",
        (0.38, 0.02, 0.28, 0.96),
    ),
    (
        "lemonade-cut.png",
        "lemon-unsplash-2-hi.jpg",
        (0.32, 0.08, 0.38, 0.78),
    ),
    (
        "cola-cut.png",
        "cola-hi-8879617.jpg",
        (0.28, 0.28, 0.46, 0.68),
    ),
]

for name, src, rect in jobs:
    cut = grabcut_rgba(os.path.join(src_dir, src), rect)
    cut.save(os.path.join(out_dir, name))
    print("cut", name, cut.size, cut.getbbox())

place_on_studio(Image.open(os.path.join(out_dir, "doogh-cut.png"))).save(
    os.path.join(out_dir, "doogh.jpg"), "JPEG", quality=91, optimize=True
)
place_on_studio(Image.open(os.path.join(out_dir, "lemonade-cut.png"))).save(
    os.path.join(out_dir, "lemonade.jpg"), "JPEG", quality=91, optimize=True
)
place_on_studio(Image.open(os.path.join(out_dir, "cola-cut.png")), bg=(236, 232, 226)).save(
    os.path.join(out_dir, "cola.jpg"), "JPEG", quality=91, optimize=True
)
print("placed")
