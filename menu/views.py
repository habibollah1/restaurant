from rest_framework.viewsets import ModelViewSet, GenericViewSet, ReadOnlyModelViewSet
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter
from django.db.models import Prefetch, Count
from django.shortcuts import get_object_or_404
from rest_framework.response import Response
from rest_framework import status, mixins
from rest_framework.decorators import action
from rest_framework.exceptions import NotAuthenticated, NotFound, ValidationError
from rest_framework.permissions import IsAdminUser, IsAuthenticated, AllowAny
from rest_framework.throttling import ScopedRateThrottle
from collections import defaultdict
from django.db import transaction
from drf_spectacular.utils import OpenApiResponse, extend_schema, extend_schema_view

from .models import Coupon, Customer, Food, Category, Comment, Cart, CartItem, Order, OrderItem, CouponUsage
from .cart_merge import (
    GuestCartMergeError,
    get_or_create_active_customer_cart,
    merge_guest_cart,
)
from .order_status import OrderNotCancelableError, cancel_order
from .serializers import AddCartItemSerializer, CartItemSerializer, FoodDetailSerializer, FoodListSerializer, CategorySerializer,\
    CouponSerializer, CustomerSerializer, CommentSerializer, CartSerializer, FoodWriteSerializer, OrderCreateSerializer, OrderForAdminSerializer, \
    OrderItemSerializer, OrderSerializer, UpdateCartItemSerializer, UpdateOrderSerializer,  ApplyCouponSerializer
from .lookups import parse_positive_int
from .paginations import DefaultPaginations
from .permissions import IsAdminOrReadOnlyAuthenticated, IsCommentOwnerOrAdmin, IsCartOwnerOrGuest, IsCartItemOwnerOrGuest
from .schema import (
    CART_ITEM_ID_PATH_PARAMETER,
    CART_PK_PATH_PARAMETER,
    CategoryConflictSerializer,
    COMMENT_ID_PATH_PARAMETER,
    FOOD_PK_PATH_PARAMETER,
    GUEST_CART_TOKEN_PARAMETER,
    ORDER_ITEM_ID_PATH_PARAMETER,
    ORDER_PK_PATH_PARAMETER,
    OrderConflictSerializer,
)


@extend_schema_view(
    list=extend_schema(responses={200: FoodListSerializer}, auth=[]),
    retrieve=extend_schema(responses={200: FoodDetailSerializer}, auth=[]),
    create=extend_schema(
        request=FoodWriteSerializer,
        responses={201: FoodDetailSerializer},
    ),
    update=extend_schema(
        request=FoodWriteSerializer,
        responses={200: FoodDetailSerializer},
    ),
    partial_update=extend_schema(
        request=FoodWriteSerializer,
        responses={200: FoodDetailSerializer},
    ),
)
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


@extend_schema_view(
    list=extend_schema(auth=[]),
    retrieve=extend_schema(auth=[]),
)
class CategoryViewSet(ModelViewSet):
    queryset = Category.objects.annotate(foods_count=Count('foods'))
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnlyAuthenticated]

    @extend_schema(
        responses={
            204: OpenApiResponse(description="Category deleted."),
            409: OpenApiResponse(
                response=CategoryConflictSerializer,
                description="Category still has related foods.",
            ),
        },
    )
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

    @extend_schema(
        methods=['GET'],
        summary="Current customer profile",
        description=(
            "Returns the Customer profile for the authenticated user "
            "(address, coordinates). Distinct from `/auth/users/me/`, which "
            "exposes account fields (username, email, names)."
        ),
        responses={200: CustomerSerializer},
    )
    @extend_schema(
        methods=['PUT'],
        summary="Update current customer profile",
        description=(
            "Updates the Customer profile for the authenticated user. "
            "`user` is read-only. Distinct from `/auth/users/me/`."
        ),
        request=CustomerSerializer,
        responses={200: CustomerSerializer},
    )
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


@extend_schema_view(
    list=extend_schema(parameters=[FOOD_PK_PATH_PARAMETER], auth=[]),
    create=extend_schema(parameters=[FOOD_PK_PATH_PARAMETER]),
    retrieve=extend_schema(
        parameters=[FOOD_PK_PATH_PARAMETER, COMMENT_ID_PATH_PARAMETER],
        auth=[],
    ),
    update=extend_schema(
        parameters=[FOOD_PK_PATH_PARAMETER, COMMENT_ID_PATH_PARAMETER],
    ),
    partial_update=extend_schema(
        parameters=[FOOD_PK_PATH_PARAMETER, COMMENT_ID_PATH_PARAMETER],
    ),
    destroy=extend_schema(
        parameters=[FOOD_PK_PATH_PARAMETER, COMMENT_ID_PATH_PARAMETER],
    ),
)
class CommentViewSet(ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = [IsCommentOwnerOrAdmin]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        self.kwargs['food_pk'] = self._validated_food_pk()

    def _validated_food_pk(self):
        food_id = parse_positive_int(self.kwargs.get('food_pk'))
        if food_id is None:
            raise ValidationError({
                'food_pk': ['A valid food id is required.'],
            })

        if not Food.objects.filter(pk=food_id).exists():
            raise NotFound()

        return food_id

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


@extend_schema_view(
    create=extend_schema(
        summary="Create cart",
        description=(
            "Creates an active cart. Anonymous callers receive a "
            "`guest_token` in the response and must send it as "
            "`X-Cart-Token` on later guest cart/item requests. "
            "Checkout (`POST /orders/`) and coupon apply require a "
            "logged-in customer."
        ),
        responses={201: CartSerializer},
    ),
    retrieve=extend_schema(
        summary="Retrieve cart",
        description=(
            "Authenticated owners use JWT. Guest carts require matching "
            "`X-Cart-Token`."
        ),
        parameters=[GUEST_CART_TOKEN_PARAMETER],
        responses={200: CartSerializer},
    ),
)
class CartViewSet(mixins.RetrieveModelMixin, mixins.CreateModelMixin, GenericViewSet,):
    serializer_class = CartSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [AllowAny()]
        if self.action in ('merge', 'apply_coupon'):
            return [IsAuthenticated()]
        if self.action == 'current':
            # current() itself accepts either JWT or a valid guest token.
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
        user = self.request.user
        if user is None or not user.is_authenticated:
            raise NotAuthenticated()

        return get_object_or_404(
            Customer,
            user=user
        )

    def get_guest_token(self):
        token = self.request.headers.get('X-Cart-Token')
        if token is None:
            return None

        token = token.strip()
        return token or None

    @extend_schema(
        summary="Current cart",
        description=(
            "Returns the active cart for the logged-in customer, creating "
            "one if needed. A guest may call the same path with a valid "
            "`X-Cart-Token` and receives only the cart owned by that token. "
            "A cart id alone is not enough. Requests without JWT and without "
            "a valid guest token are rejected."
        ),
        parameters=[GUEST_CART_TOKEN_PARAMETER],
        responses={200: CartSerializer},
    )
    @action(detail=False, methods=['GET'])
    def current(self, request):
        if request.user.is_authenticated:
            customer = self.get_customer()

            cart = get_or_create_active_customer_cart(customer)
            cart = Cart.objects.prefetch_related(
                'items__food'
            ).get(pk=cart.pk)

            serializer = self.get_serializer(cart)
            return Response(serializer.data)

        guest_token = self.get_guest_token()
        if not guest_token:
            raise NotAuthenticated()

        cart = Cart.objects.filter(
            customer__isnull=True,
            guest_token=guest_token,
            is_active=True
        ).prefetch_related('items__food').first()

        if cart is None:
            raise NotAuthenticated()

        serializer = self.get_serializer(cart)
        return Response(serializer.data)

    @extend_schema(
        summary="Apply coupon to cart",
        description=(
            "Attaches an active coupon to the authenticated customer's cart. "
            "Requires JWT. Guests cannot apply coupons."
        ),
        request=ApplyCouponSerializer,
        responses={200: CartSerializer},
    )
    @action(detail=True, methods=['POST'])
    @transaction.atomic
    def apply_coupon(self, request, pk=None):
        if not request.user.is_authenticated:
            raise NotAuthenticated()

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

    @extend_schema(
        summary="Merge guest cart into the authenticated cart",
        description=(
            "Moves the guest cart identified by `X-Cart-Token` into the "
            "logged-in customer's active cart. The cart UUID alone is not "
            "enough to claim a guest cart. Repeating the request after a "
            "successful merge does not add the quantities again."
        ),
        parameters=[GUEST_CART_TOKEN_PARAMETER],
        responses={200: CartSerializer},
    )
    @action(detail=False, methods=['POST'])
    def merge(self, request):
        guest_token = request.headers.get('X-Cart-Token')
        cart_id = request.data.get('cart_id') if isinstance(request.data, dict) else None

        try:
            result = merge_guest_cart(
                user=request.user,
                guest_token=guest_token,
                cart_id=cart_id,
            )
        except GuestCartMergeError as exc:
            return Response(
                {'detail': exc.message},
                status=exc.status_code,
            )

        cart = Cart.objects.prefetch_related('items__food').get(
            pk=result['cart'].pk
        )
        return Response(
            {
                'cart': CartSerializer(
                    cart,
                    context={'request': request},
                ).data,
                'merged': not result['already_merged'],
                'already_merged': result['already_merged'],
                'notices': result['notices'],
            },
            status=status.HTTP_200_OK,
        )


@extend_schema_view(
    list=extend_schema(
        parameters=[GUEST_CART_TOKEN_PARAMETER, CART_PK_PATH_PARAMETER],
        responses={200: CartItemSerializer},
    ),
    retrieve=extend_schema(
        parameters=[
            GUEST_CART_TOKEN_PARAMETER,
            CART_PK_PATH_PARAMETER,
            CART_ITEM_ID_PATH_PARAMETER,
        ],
        responses={200: CartItemSerializer},
    ),
    create=extend_schema(
        parameters=[GUEST_CART_TOKEN_PARAMETER, CART_PK_PATH_PARAMETER],
        request=AddCartItemSerializer,
        responses={201: CartItemSerializer},
        description=(
            "Add an item to a cart. Guests must send `X-Cart-Token` matching "
            "the cart. Authenticated users use JWT ownership instead."
        ),
    ),
    partial_update=extend_schema(
        parameters=[
            GUEST_CART_TOKEN_PARAMETER,
            CART_PK_PATH_PARAMETER,
            CART_ITEM_ID_PATH_PARAMETER,
        ],
        request=UpdateCartItemSerializer,
        responses={200: CartItemSerializer},
    ),
    destroy=extend_schema(
        parameters=[
            GUEST_CART_TOKEN_PARAMETER,
            CART_PK_PATH_PARAMETER,
            CART_ITEM_ID_PATH_PARAMETER,
        ],
    ),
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


@extend_schema_view(
    create=extend_schema(
        summary="Create order from cart",
        description=(
            "Converts the authenticated customer's active cart into an order. "
            "Request body uses `cart_id` (UUID). Guests cannot checkout; "
            "login is required. Response is the created order payload."
        ),
        request=OrderCreateSerializer,
        responses={201: OrderSerializer},
    ),
    list=extend_schema(responses={200: OrderSerializer}),
    retrieve=extend_schema(responses={200: OrderSerializer}),
    partial_update=extend_schema(
        request=UpdateOrderSerializer,
        responses={
            400: OpenApiResponse(
                description=(
                    "Direct status updates are rejected. "
                    "Cancel unpaid orders via POST /orders/{id}/cancel/."
                ),
            ),
        },
        description=(
            "Direct order status PATCH is disabled. "
            "Use POST /orders/{id}/cancel/ for controlled cancellation."
        ),
    ),
    destroy=extend_schema(
        responses={
            204: OpenApiResponse(description="Order deleted."),
            409: OpenApiResponse(
                response=OrderConflictSerializer,
                description="Order has payment records and cannot be deleted.",
            ),
        },
    ),
)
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

    def partial_update(self, request, *args, **kwargs):
        return Response(
            {
                "detail": (
                    "Direct order status updates are not allowed. "
                    "Use POST /orders/{id}/cancel/ to cancel an unpaid order."
                ),
            },
            status=status.HTTP_400_BAD_REQUEST,
        )

    def update(self, request, *args, **kwargs):
        return self.partial_update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        with transaction.atomic():
            try:
                order = (
                    self.get_queryset()
                    .select_for_update()
                    .get(pk=kwargs["pk"])
                )
            except Order.DoesNotExist:
                return Response(status=status.HTTP_404_NOT_FOUND)

            if order.payments.exists():
                return Response(
                    {
                        "detail": (
                            "Orders with payment records cannot be deleted."
                        ),
                    },
                    status=status.HTTP_409_CONFLICT,
                )

            order.delete()

        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        request=None,
        responses={
            200: OrderSerializer,
            401: OpenApiResponse(description="Authentication required."),
            404: OpenApiResponse(description="Order not found for this user."),
            409: OpenApiResponse(
                response=OrderConflictSerializer,
                description="Order cannot be canceled (e.g. already paid).",
            ),
        },
        description=(
            "Cancel an unpaid order owned by the authenticated customer "
            "(staff may cancel any unpaid order). Idempotent when already "
            "canceled. Does not alter PENDING payment rows."
        ),
    )
    @action(detail=True, methods=['post'], url_path='cancel')
    def cancel(self, request, pk=None):
        order = self.get_object()
        try:
            canceled = cancel_order(order.pk)
        except OrderNotCancelableError as exc:
            return Response(
                {"detail": str(exc)},
                status=status.HTTP_409_CONFLICT,
            )

        canceled = Order.objects.select_related(
            'coupon',
            'customer__user',
        ).prefetch_related(
            Prefetch(
                'items',
                queryset=OrderItem.objects.select_related('food'),
            )
        ).get(pk=canceled.pk)

        serializer_class = (
            OrderForAdminSerializer
            if request.user.is_staff
            else OrderSerializer
        )
        return Response(
            serializer_class(
                canceled,
                context=self.get_serializer_context(),
            ).data,
            status=status.HTTP_200_OK,
        )


@extend_schema_view(
    list=extend_schema(parameters=[ORDER_PK_PATH_PARAMETER]),
    retrieve=extend_schema(
        parameters=[ORDER_PK_PATH_PARAMETER, ORDER_ITEM_ID_PATH_PARAMETER],
    ),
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