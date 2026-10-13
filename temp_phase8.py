from pathlib import Path
import re
print("===== SETTINGS PAGINATION / FILTER =====")
text=Path("config/settings.py").read_text(encoding="utf-8")
for pattern in ("REST_FRAMEWORK","PAGE_SIZE","DEFAULT_PAGINATION_CLASS","DEFAULT_FILTER_BACKENDS"):
    idx=text.find(pattern)
    print("\n--",pattern)
    print(text[max(0,idx-80):idx+300] if idx>=0 else "NOT FOUND")
print("\n===== VIEWS FILTER/PAGINATION CLASSES =====")
v=Path("menu/views.py").read_text(encoding="utf-8")
for name in ["FoodViewSet","CategoryViewSet","CouponViewSet","CustomerViewSet","CommentViewSet","CartViewSet","CartItemViewSet","OrderViewset","OrderItemViewset"]:
    idx=v.find(f"class {name}")
    print("\n",name)
    # look within ~ 800 chars and print relevant attrs
    chunk=v[idx:idx+1000]
    print(chunk)
PY