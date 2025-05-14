from django.urls import path
# from rest_framework import routers
from rest_framework_nested import routers

from . import views

router = routers.DefaultRouter()

router.register('foods', views.FoodViewSet, basename='food')
router.register('categories', views.CategoryViewSet, basename='category')
router.register('coupens', views.CoupenViewSet, basename='coupen')
router.register('customers', views.CustomerViewSet, basename='customer')


food_routers = routers.NestedDefaultRouter(router, 'foods', lookup='food')
food_routers.register('comments', views.CommentViewSet, basename='comments_food')

urlpatterns = router.urls + food_routers.urls
   