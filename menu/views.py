from rest_framework.viewsets import ModelViewSet, GenericViewSet, ReadOnlyModelViewSet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Prefetch, Count
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework import status, mixins
from rest_framework.decorators import action
from rest_framework.permissions import IsAdminUser, IsAuthenticated, AllowAny
from rest_framework.throttling import ScopedRateThrottle
from collections import defaultdict
from django.db import transaction

from .models import Coupon, Customer, Food, Category, Comment, Cart, CartItem, Order, OrderItem, CouponUsage
from .serializers import AddCartItemSerializer, CartItemSerializer, FoodDetailSerializer, FoodListSerializer, CategorySerializer,\
    CouponSerializer, CustomerSerializer, CommentSerializer, CartSerializer, FoodWriteSerializer, OrderCreateSerializer, OrderForAdminSerializer, \
    OrderItemSerializer, OrderSerializer, UpdateCartItemSerializer, UpdateOrderSerializer,  ApplyCouponSerializer
from .paginations import DefaultPaginations
from .permissions import IsAdminOrReadOnlyAuthenticated, IsCommentOwnerOrAdmin, IsCartOwnerOrGuest, IsCartItemOwnerOrGuest


class FoodViewSet(ModelViewSet):
    queryset = Food.objects.select_related('category').prefetch_related(
        Prefetch('related_foods', queryset=Food.objects.select_related('category')))
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'price']
    search_fields = ['name', 'category__name']
    pagination_class = DefaultPaginations
    permission_classes = [IsAdminOrReadOnlyAuthenticated]

    def get_serializer_class(self):
        if self.action == 'list':
            return FoodListSerializer

        if self.action == 'retrieve':
            return FoodDetailSerializer

        if self.action in ['create', 'update', 'partial_update']:
            return FoodWriteSerializer

        return FoodDetailSerializer
    

class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.annotate(foods_count=Count('foods'))
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnlyAuthenticated]

    def destroy(self, request, pk):
        category = get_object_or_404(
            Category.objects.prefetch_related('foods'),
            pk=pk
        )

        if category.foods.count() > 0:
            return Response(
                {
                    'error': 'there are foods using this category. Please remove them first.'
                },
                status=status.HTTP_409_CONFLICT
            )

        category.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)
     

class CouponViewSet(ModelViewSet):
    queryset = Coupon.objects.all()
    serializer_class = CouponSerializer
    permission_classes = [IsAdminUser]


class CustomerViewSet(ReadOnlyModelViewSet):
    queryset = Customer.objects.all()
    serializer_class = CustomerSerializer
    permission_classes = [IsAdminUser]

    @action(
        detail=False,
        methods=['GET', 'PUT'],
        permission_classes=[IsAuthenticated]
    )
    def me(self, request):
        customer = get_object_or_404(
            Customer,
            user=request.user
        )

        if request.method == 'GET':
            serializer = CustomerSerializer(customer)
            return Response(serializer.data)

        serializer = CustomerSerializer(
            customer,
            data=request.data
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data)


class CommentViewSet(ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [IsCommentOwnerOrAdmin]

    def get_queryset(self):
        food_pk = self.kwargs.get('food_pk')

        # برای مشاهده یک کامنت مشخص
        if self.request.method == 'GET':
            queryset = Comment.objects.filter(food_id=food_pk)
            if not self.request.user.is_staff:
                queryset = queryset.filter(
                    status=Comment.COMMENT_STATUS_APPROVED
                )
            return queryset

        # create comment
        if self.request.method == 'POST':
            return Comment.objects.filter(food_id=food_pk)

        # PUT / PATCH / DELETE
        queryset = Comment.objects.filter(
            food_id=food_pk
        )

        if not self.request.user.is_staff:
            queryset = queryset.filter(
                user=self.request.user
            )
        return queryset

    def list(self, request, *args, **kwargs):
        food_pk = self.kwargs.get('food_pk')

        queryset = Comment.objects.filter(food_id=food_pk)

        if not request.user.is_staff:
            queryset = queryset.filter(status=Comment.COMMENT_STATUS_APPROVED)

        comments = list(queryset.select_related('user').order_by('datetime_created'))

        replies_by_parent = defaultdict(list)

        for comment in comments:
            if comment.to_id:
                replies_by_parent[comment.to_id].append(comment)

        for comment in comments:
            comment._comment_replies = replies_by_parent.get(comment.id, [])

        root_comments = [
            comment for comment in comments
            if comment.to_id is None
        ]

        serializer = self.get_serializer(root_comments, many=True)

        return Response(serializer.data)

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['food_pk'] = self.kwargs.get('food_pk')
        return context


class CartViewSet(mixins.RetrieveModelMixin, mixins.CreateModelMixin, GenericViewSet,):
    serializer_class = CartSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [AllowAny()]
        return [IsCartOwnerOrGuest()]

    def get_throttles(self):
        throttles = super().get_throttles()
        if getattr(self, 'action', None) == 'apply_coupon':
            self.throttle_scope = 'apply_coupon'
            throttles.append(ScopedRateThrottle())
        return throttles

    def get_queryset(self):
        if self.request.user.is_authenticated:
            return Cart.objects.filter(
                customer__user=self.request.user,
                is_active=True
            ).prefetch_related('items__food')

        guest_token = self.request.headers.get('X-Cart-Token')

        if not guest_token:
            return Cart.objects.none()

        return Cart.objects.filter(
            customer__isnull=True,
            guest_token=guest_token,
            is_active=True
        ).prefetch_related('items__food')

    def get_customer(self):
        return get_object_or_404(
            Customer,
            user=self.request.user
        )

    @action(detail=False, methods=['GET'])
    def current(self, request):
        customer = self.get_customer()

        cart = Cart.objects.filter(
            customer=customer,
            is_active=True
        ).prefetch_related('items__food').first()

        if cart is None:
            cart = Cart.objects.create(
                customer=customer
            )

            cart = Cart.objects.prefetch_related(
                'items__food'
            ).get(pk=cart.pk)

        serializer = self.get_serializer(cart)
        return Response(serializer.data)

    @action(detail=True, methods=['POST'])
    @transaction.atomic
    def apply_coupon(self, request, pk=None):
        customer = self.get_customer()

        cart = get_object_or_404(
            Cart.objects.prefetch_related('items__food').filter(
                pk=pk,
                customer=customer,
                is_active=True
            )
        )

        serializer = ApplyCouponSerializer(
            data=request.data,
            context={
                'cart': cart,
                'request': request,
            }
        )

        serializer.is_valid(raise_exception=True)
        serializer.save()

        cart = Cart.objects.prefetch_related(
            'items__food'
        ).get(pk=cart.pk)

        return Response(
            CartSerializer(
                cart,
                context={'request': request}
            ).data,
            status=status.HTTP_200_OK
        )
    

class CartItemViewSet(ModelViewSet):
    http_method_names = ['get', 'post', 'patch', 'delete']

    def get_permissions(self):
        if self.action == 'create':
            return [AllowAny()]

        return [IsCartItemOwnerOrGuest()]

    def get_queryset(self):
        cart_pk = self.kwargs['cart_pk']

        if self.request.user.is_authenticated:
            return CartItem.objects.filter(
                cart__pk=cart_pk,
                cart__customer__user=self.request.user,
                cart__is_active=True
            ).select_related('food')

        guest_token = self.request.headers.get('X-Cart-Token')

        if not guest_token:
            return CartItem.objects.none()

        return CartItem.objects.filter(
            cart__pk=cart_pk,
            cart__customer__isnull=True,
            cart__guest_token=guest_token,
            cart__is_active=True
        ).select_related('food')

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return AddCartItemSerializer
        elif self.request.method == 'PATCH':
            return UpdateCartItemSerializer

        return CartItemSerializer

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context['cart_pk'] = self.kwargs['cart_pk']
        context['request'] = self.request
        return context
    

class OrderViewset(ModelViewSet):
    http_method_names = ['get', 'post', 'patch', 'delete', 'options', 'head']

    def get_permissions(self):
        if self.action in ['update', 'partial_update', 'destroy']:
            return [IsAdminUser()]
        return [IsAuthenticated()]

    def get_queryset(self):
        queryset = Order.objects.select_related('coupon').prefetch_related(
            Prefetch('items', OrderItem.objects.select_related('food'))
        ).select_related('customer__user').all()
        
        
        if self.request.user.is_staff:
            return queryset.select_related('customer__user')
        return queryset.filter(customer__user_id=self.request.user.id)

    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        if self.action in ['update', 'partial_update']:
            return UpdateOrderSerializer
        if self.request.user.is_staff:
            return OrderForAdminSerializer
        return OrderSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = serializer.save()

        order = Order.objects.select_related(
            'coupon',
            'customer__user'
        ).prefetch_related(
            Prefetch(
                'items',
                queryset=OrderItem.objects.select_related('food')
            )
        ).get(pk=order.pk)

        return Response(
            OrderSerializer(
                order,
                context=self.get_serializer_context()
            ).data,
            status=status.HTTP_201_CREATED
        )
    

class OrderItemViewset(ReadOnlyModelViewSet):
    serializer_class = OrderItemSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = OrderItem.objects.select_related(
            'food',
            'order__customer__user'
        )

        qs = qs.filter(
            order_id=self.kwargs['order_pk']
        )

        if self.request.user.is_staff:
            return qs

        return qs.filter(
            order__customer__user=self.request.user
        )