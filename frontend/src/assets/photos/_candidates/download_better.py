import os
import urllib.request

OUT = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"

URLS = {
    "lemon-18187120.jpg": "https://images.pexels.com/photos/18187120/pexels-photo-18187120.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "lemon-18509675.jpg": "https://images.pexels.com/photos/18509675/pexels-photo-18509675.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "lemon-36032864.jpg": "https://images.pexels.com/photos/36032864/pexels-photo-36032864.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "lemon-25935078.jpg": "https://images.pexels.com/photos/25935078/pexels-photo-25935078.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "cola-14973093.jpg": "https://images.pexels.com/photos/14973093/pexels-photo-14973093.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "cola-16404143.jpg": "https://images.pexels.com/photos/16404143/pexels-photo-16404143.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "baba-38399721.jpg": "https://images.pexels.com/photos/38399721/pexels-photo-38399721.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "mezze-8551515.jpg": "https://images.pexels.com/photos/8551515/pexels-photo-8551515.jpeg?auto=compress&cs=tinysrgb&w=1800",
    "lassi-full.jpg": "https://images.pexels.com/photos/18142603/pexels-photo-18142603.jpeg?auto=compress&cs=tinysrgb&w=2000",
}

for name, url in URLS.items():
    dest = os.path.join(OUT, name)
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "image/avif,image/webp,image/*,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=40) as resp:
            data = resp.read()
        with open(dest, "wb") as f:
            f.write(data)
        print(f"OK {name} {len(data)} bytes")
    except Exception as exc:
        print(f"FAIL {name}: {exc}")
