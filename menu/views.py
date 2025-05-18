from django.shortcuts import render
from rest_framework.viewsets import ModelViewSet

from .models import Coupon, Customer, Food, Category, Comment
from .serializers import FoodSerializer, CategorySerializer, CouponSerializer, CustomerSerializer, CommentSerializer
    

class FoodViewSet(ModelViewSet):
    queryset = Food.objects.select_related('category').all()
    serializer_class = FoodSerializer


class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class CouponViewSet(ModelViewSet):
    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer


class CustomerViewSet(ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer


class CommentViewSet(ModelViewSet):
    serializer_class = CommentSerializer

    def get_queryset(self):
        food_pk = self.kwargs['food_pk']
        Comment.objects.filter(food_id=food_pk).select_related('to').all()

    def get_serializer_context(self):
        return {'food_pk': self.kwargs['food_pk']}
    