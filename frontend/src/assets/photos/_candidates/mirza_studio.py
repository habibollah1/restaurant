import os
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageDraw

src = r"e:\restaurant\frontend\src\assets\photos\_candidates\dips-15108363-hi.jpg"
out = r"e:\restaurant\frontend\src\assets\photos\_candidates\finals\mirza-plate.jpg"
W, H = 1600, 716
CREAM = (246, 239, 228)

bgr = cv2.imread(src)
h, w = bgr.shape[:2]
scale = min(1.0, 1200 / max(h, w))
small = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
sh, sw = small.shape[:2]
rect = (int(sw * 0.18), int(sh * 0.08), int(sw * 0.64), int(sh * 0.42))
mask = np.zeros((sh, sw), np.uint8)
bgd = np.zeros((1, 65), np.float64)
fgd = np.zeros((1, 65), np.float64)
cv2.grabCut(small, mask, rect, bgd, fgd, 6, cv2.GC_INIT_WITH_RECT)
keep = np.where((mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD), 255, 0).astype("uint8")
keep = cv2.resize(keep, (w, h), interpolation=cv2.INTER_LINEAR)
keep = cv2.GaussianBlur(keep, (7, 7), 0)
rgba = cv2.cvtColor(bgr, cv2.COLOR_BGR2BGRA)
rgba[:, :, 3] = keep
subject = Image.fromarray(cv2.cvtColor(rgba, cv2.COLOR_BGRA2RGBA))
subject.save(r"e:\restaurant\frontend\src\assets\photos\_candidates\finals\mirza-cut.png")

bbox = subject.getbbox()
subject = subject.crop(bbox)
target_w = int(W * 0.72)
scale = target_w / subject.width
nw, nh = int(subject.width * scale), int(subject.height * scale)
if nh > int(H * 0.92):
    scale = (H * 0.92) / subject.height
    nw, nh = int(subject.width * scale), int(subject.height * scale)
subject = subject.resize((nw, nh), Image.Resampling.LANCZOS)

canvas = Image.new("RGB", (W, H), CREAM)
draw = ImageDraw.Draw(canvas)
for y in range(H):
    shade = int(10 * (y / H))
    draw.line([(0, y), (W, y)], fill=(CREAM[0] - shade, CREAM[1] - shade, CREAM[2] - shade))
canvas = canvas.convert("RGBA")
x = (W - nw) // 2
y = (H - nh) // 2 + 8
shadow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
sd = ImageDraw.Draw(shadow)
sd.ellipse((x + 40, y + nh - 20, x + nw - 40, y + nh + 16), fill=(80, 60, 40, 50))
shadow = shadow.filter(ImageFilter.GaussianBlur(radius=10))
canvas = Image.alpha_composite(canvas, shadow)
canvas.paste(subject, (x, y), subject)
final = ImageEnhance.Sharpness(canvas.convert("RGB")).enhance(1.1)
final.save(out, "JPEG", quality=92, optimize=True)
print("saved", out, final.size)
