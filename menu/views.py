from rest_framework.viewsets import ModelViewSet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Prefetch, Count
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework import status, mixins
from rest_framework.viewsets import GenericViewSet
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated

from .models import Coupon, Customer, Food, Category, Comment, Cart, CartItem
from .serializers import AddCartItemSerializer, CartItemSerializer, FoodDetailSerializer, FoodListSerializer, CategorySerializer,\
    CouponSerializer, CustomerSerializer, CommentSerializer, CartSerializer, UpdateCartItemSerializer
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

    def destroy(self, request, pk):
        category = get_object_or_404(Category.objects.prefetch_related('foods'), pk=pk)
        if category.foods.count() > 0:
            return Response({'error': 'there is some foods including this category. please remove them first'},
                            status=status.HTTP_405_METHOD_NOT_ALLOWED)
        category.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
     

class CouponViewSet(ModelViewSet):
    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer


class CustomerViewSet(ModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAdminUser]

    @action(detail=False, methods=['GET', 'PUT'], permission_classes=[IsAuthenticated])
    def me(self, request):
        user_id = request.user.id
        customer = Customer.objects.get(user_id=user_id)
        if request.method == 'GET':
            serializer = CustomerSerializer(customer)
            return Response(serializer.data)
        elif request.method == "PUT":
            serializer = CustomerSerializer(customer, data=request.data)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response(serializer.data)
        

class CommentViewSet(ModelViewSet):
    serializer_class = CommentSerializer
    
    def get_queryset(self):
        food_pk = self.kwargs.get('food_pk')

        return Comment.objects.filter(
            food_id=food_pk, 
            status=Comment.COMMENT_STATUS_APPROVED,
            to__isnull=True
        ).prefetch_related(
            Prefetch('replies',
                    queryset=Comment.objects.filter(
                    status=Comment.COMMENT_STATUS_APPROVED).prefetch_related('replies')))
        
    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['food_pk'] = self.kwargs.get('food_pk')
        return context


class CartViewSet(mixins.CreateModelMixin,
                mixins.RetrieveModelMixin,
                mixins.DestroyModelMixin,
                GenericViewSet,
                ):
    queryset = Cart.objects.prefetch_related('items__food')
    serializer_class = CartSerializer
    

class CartItemViewSet(ModelViewSet):
    http_method_names = ['get', 'post', 'patch', 'delete']

    def get_queryset(self):
        cart_pk = self.kwargs['cart_pk']
        queryset = CartItem.objects.filter(cart_id=cart_pk).prefetch_related('food').all()
        return queryset

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return AddCartItemSerializer
        elif self.request.method == 'PATCH':
            return UpdateCartItemSerializer
        return CartItemSerializer
    
    def get_serializer_context(self):
        return {'cart_pk': self.kwargs['cart_pk']}
    
