from PIL import Image, ImageEnhance, ImageFilter
import os

src_dir = r"e:\restaurant\frontend\src\assets\photos\_candidates"
out_dir = os.path.join(src_dir, "finals")
os.makedirs(out_dir, exist_ok=True)

W, H = 1600, 716


def polish(im):
    im = ImageEnhance.Contrast(im).enhance(1.05)
    im = ImageEnhance.Color(im).enhance(1.04)
    im = ImageEnhance.Sharpness(im).enhance(1.16)
    im = im.filter(ImageFilter.UnsharpMask(radius=1.1, percent=75, threshold=2))
    return im


def cover_crop(im, box=None, focus_y=0.5):
    im = im.convert("RGB")
    if box:
        im = im.crop(box)
    target_ratio = W / H
    w, h = im.size
    if w / h > target_ratio:
        nw = int(h * target_ratio)
        left = (w - nw) // 2
        im = im.crop((left, 0, left + nw, h))
    else:
        nh = int(w / target_ratio)
        top = int((h - nh) * focus_y)
        top = max(0, min(top, h - nh))
        im = im.crop((0, top, w, top + nh))
    return im.resize((W, H), Image.Resampling.LANCZOS)


def extend_background(im, source_box=None, pad=0.98):
    """Keep the full product visible and extend only the studio background."""
    im = im.convert("RGB")
    if source_box:
        im = im.crop(source_box)

    scale = (H * pad) / im.height
    nw, nh = max(1, int(im.width * scale)), max(1, int(im.height * scale))
    subject = im.resize((nw, nh), Image.Resampling.LANCZOS)

    canvas = Image.new("RGB", (W, H))
    y = (H - nh) // 2

    if nw >= W:
        left = (nw - W) // 2
        canvas.paste(subject.crop((left, 0, left + W, nh)), (0, y))
        if y > 0:
            top_strip = subject.crop((left, 0, left + W, 6)).resize((W, y), Image.Resampling.LANCZOS)
            bot_h = H - (y + nh)
            canvas.paste(top_strip, (0, 0))
            if bot_h > 0:
                bot_strip = subject.crop((left, nh - 6, left + W, nh)).resize((W, bot_h), Image.Resampling.LANCZOS)
                canvas.paste(bot_strip, (0, y + nh))
        return canvas

    left_pad = (W - nw) // 2
    right_pad = W - nw - left_pad
    strip = max(10, nw // 14)

    left_strip = subject.crop((0, 0, strip, nh)).resize((left_pad, nh), Image.Resampling.LANCZOS)
    right_strip = subject.crop((nw - strip, 0, nw, nh)).resize((right_pad, nh), Image.Resampling.LANCZOS)

    canvas.paste(left_strip, (0, y))
    canvas.paste(subject, (left_pad, y))
    canvas.paste(right_strip, (left_pad + nw, y))

    if y > 0:
        top = canvas.crop((0, y, W, y + 6)).resize((W, y), Image.Resampling.LANCZOS)
        canvas.paste(top, (0, 0))
        bot_h = H - (y + nh)
        if bot_h > 0:
            bot = canvas.crop((0, y + nh - 6, W, y + nh)).resize((W, bot_h), Image.Resampling.LANCZOS)
            canvas.paste(bot, (0, y + nh))
    return canvas


jobs = [
    ("doogh.jpg", "doogh-hi-18142603.jpg", "extend", None, 0.5),
    ("lemonade.jpg", "lemon-unsplash-2-hi.jpg", "extend", (280, 0, 1680, 3600), 0.5),
    ("cola.jpg", "cola-hi-8879617.jpg", "extend", None, 0.5),
    ("mirza-ghasemi.jpg", "dips-15108363-hi.jpg", "cover", (80, 20, 1680, 1100), 0.28),
]

for name, src, mode, box, focus_y in jobs:
    im = Image.open(os.path.join(src_dir, src))
    out = extend_background(im, box) if mode == "extend" else cover_crop(im, box, focus_y)
    out = polish(out)
    dest = os.path.join(out_dir, name)
    out.save(dest, "JPEG", quality=91, optimize=True)
    print(name, out.size, os.path.getsize(dest))
