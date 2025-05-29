from rest_framework.viewsets import ModelViewSet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Prefetch, Count, Q

from .models import Coupon, Customer, Food, Category, Comment
from .serializers import FoodDetailSerializer, FoodListSerializer, CategorySerializer, CouponSerializer, CustomerSerializer, CommentSerializer
from .paginations import DefaultPaginations
    

class FoodViewSet(ModelViewSet):
    queryset = Food.objects.select_related('category').prefetch_related(
        Prefetch('comments', queryset=Comment.objects.filter(status=Comment.COMMENT_STATUS_APPROVED)),
        Prefetch('related_foods', queryset=Food.objects.select_related('category'))
    )
   
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'price']
    search_fields = ['name', 'category__name']
    pagination_class = DefaultPaginations


    def get_serializer_class(self):
        if self.action == 'list':
            return FoodListSerializer
        return FoodDetailSerializer


class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.annotate(foods_count=Count('foods'))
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
        return Comment.objects.filter(status='a',food_id=food_pk).select_related('to', 'food')

    def get_serializer_context(self):
        return {'food_pk': self.kwargs['food_pk']}
    