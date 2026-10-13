from pathlib import Path
import re
files=["menu/tests/test_food_api.py","menu/tests/test_comment_api.py","menu/tests/test_coupon_api.py","menu/tests/test_order_api.py","menu/tests/test_cart_api.py"]
for f in files:
    print("==",f)
    lines=Path(f).read_text(encoding="utf-8").splitlines()
    for i,l in enumerate(lines,1):
        s=l.strip().lower()
        if s.startswith("def test") and ("filter" in s or "search" in s or "order" in s or "page" in s or "pagination" in s):
            print(i,l.strip())
PY