from django.urls import path
from rest_framework_nested import routers

from . import views

router = routers.DefaultRouter()

router.register('foods', views.FoodViewSet, basename='food')
router.register('categories', views.CategoryViewSet, basename='category')
router.register('coupons', views.CouponViewSet, basename='coupon')
router.register('customers', views.CustomerViewSet, basename='customer')
router.register('carts', views.CartViewSet, basename='cart')
router.register('orders', views.OrderViewset, basename='order')


food_routers = routers.NestedDefaultRouter(router, 'foods', lookup='food')
food_routers.register('comments', views.CommentViewSet, basename='comments_food')

cart_routers = routers.NestedDefaultRouter(router, 'carts', lookup='cart')  
cart_routers.register('items', views.CartItemViewSet, basename='cart_items')

order_routers = routers.NestedDefaultRouter(router, 'orders', lookup='order')
order_routers.register('items', views.OrderItemViewset, basename='order-items')


urlpatterns = router.urls + food_routers.urls + cart_routers.urls + order_routers.urls
   