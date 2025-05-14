from django.shortcuts import render
from rest_framework.viewsets import ModelViewSet

from .models import Coupen, Customer, Food, Category, Comment
from .serializers import FoodSerializer, CategorySerializer, CoupenSerializer, CustomerSerializer, CommentSerializer
    

class FoodViewSet(ModelViewSet):
    queryset = Food.objects.select_related('category').all()
    serializer_class = FoodSerializer


class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer


class CoupenViewSet(ModelViewSet):
    queryset = Coupen.objects.all()
    serializer_class = CoupenSerializer


class CustomerViewSet(ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer

class CommentViewSet(ModelViewSet):
    queryset = Comment.objects.select_related('to').all()
    serializer_class = CommentSerializer

