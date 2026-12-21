from collections import defaultdict
from django.shortcuts import get_object_or_404
from rest_framework import serializers
from django.utils.text import slugify, Truncator
from django.db import transaction
from django.utils import timezone
from decimal import Decimal, ROUND_HALF_UP
from django.utils.html import strip_tags
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from .models import Cart, CartItem, Category, Coupon, Customer, \
        Food, Comment, Order, OrderItem
from .cart_merge import food_is_orderable
from .coupons import (
    attached_cart_coupon_issue,
    count_active_coupon_holds,
    customer_has_blocking_coupon_usage,
    reserve_coupon_for_order,
)
from .order_status import settle_free_order

_DECIMAL_MONEY = serializers.DecimalField(max_digits=20, decimal_places=2)


def round_order_total_toman(amount):
    """
    Round the final payable order total to the nearest whole toman.

    Uses ROUND_HALF_UP so values like 85.50 become 86.
    Internal line/discount calculations may keep finer precision;
    only the stored Order.total_price is normalized here.
    """
    return Decimal(amount).quantize(Decimal("1"), rounding=ROUND_HALF_UP)


class CouponSerializer(serializers.ModelSerializer):
    code = serializers.CharField(read_only=True)

    class Meta:
        model = Coupon
        fields = [
        'id',
        'code',
        'discount',
        'discount_type',
        'expiration_date',
        'minimum_purchase',
        'active',
        'max_usage',
    ]

    def validate(self, attrs):
        discount = attrs.get(
            'discount',
            getattr(self.instance, 'discount', None),
        )
        discount_type = attrs.get(
            'discount_type',
            getattr(self.instance, 'discount_type', None),
        )
        if (
            discount is not None
            and discount_type == Coupon.DISCOUNT_PERCENT
            and discount > Decimal('100')
        ):
            raise serializers.ValidationError({
                'discount': 'Percentage discounts cannot exceed 100.',
            })
        if discount is not None and discount < Decimal('0.00'):
            raise serializers.ValidationError({
                'discount': 'Discount cannot be negative.',
            })
        return attrs


class ApplyCouponSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=100)

    def validate_code(self, value):
        try:
            coupon = Coupon.objects.get(code=value, active=True)
        except Coupon.DoesNotExist:
            raise serializers.ValidationError('کد کوپن معتبر نیست.')

        now = timezone.now()

        if coupon.start_date > now:
            raise serializers.ValidationError('این کوپن هنوز فعال نشده است.')

        if coupon.expiration_date < now:
            raise serializers.ValidationError('اعتبار این کوپن به پایان رسیده است.')

        cart = self.context['cart']

        if cart.customer is None:
            raise serializers.ValidationError('برای استفاده از کوپن باید وارد حساب خود شوید.')

        if customer_has_blocking_coupon_usage(coupon, cart.customer):
            raise serializers.ValidationError(
                'شما قبلاً از این کوپن استفاده کرده‌اید یا رزرو فعالی دارید.'
            )

        if coupon.max_usage > 0:
            if count_active_coupon_holds(coupon) >= coupon.max_usage:
                raise serializers.ValidationError(
                    'ظرفیت استفاده از این کوپن پر شده است.'
                )

        cart_total = sum(
            (item.quantity * item.food.final_price
             for item in cart.items.select_related('food').all()),
            Decimal('0')
        )

        if cart_total < coupon.minimum_purchase:
            raise serializers.ValidationError(
                'مبلغ خرید شما به حداقل مبلغ لازم برای استفاده از این کوپن نرسیده است.'
            )

        self.context['coupon'] = coupon
        return value

    def create(self, validated_data):
        cart = self.context['cart']
        coupon = self.context['coupon']

        cart.coupon = coupon
        cart.save(update_fields=['coupon', 'updated_at'])

        return cart

    def update(self, instance, validated_data):
        return instance


class CategorySerializer(serializers.ModelSerializer):
    foods_count = serializers.SerializerMethodField()
    slug = serializers.SlugField(read_only=True, allow_unicode=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'slug', 'description', 'featured', 'foods_count']

    @extend_schema_field(OpenApiTypes.INT)
    def get_foods_count(self, obj):
        annotated_value = getattr(obj, "foods_count", None)
        if annotated_value is not None:
            return annotated_value
        return obj.foods.count()


class FoodWriteSerializer(serializers.ModelSerializer):
    category = serializers.PrimaryKeyRelatedField(
        queryset=Category.objects.all()
    )

    class Meta:
        model = Food
        fields = [
            'id',
            'category',
            'name',
            'description',
            'price',
        ]

    def update(self, instance, validated_data):
        if 'name' in validated_data:
            validated_data['slug'] = slugify(validated_data['name'])
        return super().update(instance, validated_data)

    def create(self, validated_data):
        validated_data['slug'] = slugify(validated_data['name'])
        return super().create(validated_data)


class FoodListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(
        source='category.name',
        read_only=True
    )

    class Meta:
        model = Food
        fields = [
            'id',
            'name',
            'category_name',
            'price',
            'final_price',
            'description',
        ]

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if data.get('description'):
            data['description'] = Truncator(strip_tags(data['description'])).chars(100)
        return data


class FoodDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    related_foods = FoodListSerializer(many=True, read_only=True)

    class Meta:
        model = Food
        fields = [
            'id',
            'name',
            'category',
            'description',
            'price',
            'final_price',
            'related_foods',
            'datetime_created',
            'datetime_modified',
        ]


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'user', 'address', 'coordinates']
        read_only_fields = ['user']


class RecursiveCommentSerializer(serializers.ModelSerializer):
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            'id',
            'user',
            'name',
            'body',
            'to',
            'datetime_created',
            'replies'
        ]
        read_only_fields = ['user', 'datetime_created']

    @extend_schema_field(serializers.ListField(child=serializers.DictField()))
    def get_replies(self, obj):
        replies = getattr(obj, '_comment_replies', [])
        return RecursiveCommentSerializer(
            replies,
            many=True,
            context=self.context
        ).data



class CommentSerializer(serializers.ModelSerializer):
    replies = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = [
            'id',
            'food',
            'user',
            'name',
            'body',
            'status',
            'to',
            'datetime_created',
            'replies'
        ]
        read_only_fields = [
            'id',
            'user',
            'status',
            'datetime_created',
            'food',
            'name',
        ]

    @extend_schema_field(RecursiveCommentSerializer(many=True))
    def get_replies(self, obj):
        replies = getattr(obj, '_comment_replies', [])

        return RecursiveCommentSerializer(
            replies,
            many=True,
            context=self.context
        ).data

    def create(self, validated_data):
        food_pk = self.context['food_pk']
        request = self.context['request']
        to_comment = validated_data.get('to')

        if to_comment and to_comment.food_id != int(food_pk):
            raise serializers.ValidationError({
                'to': 'The comment you want to reply to was not found in this food.'
            })

        return Comment.objects.create(
            food_id=food_pk,
            user=request.user,
            name=request.user.username,
            **validated_data
        )


class UpdateCartItemSerializer(serializers.ModelSerializer):
    quantity = serializers.IntegerField(min_value=1, max_value=32767)

    class Meta:
        model = CartItem
        fields = ['quantity']


class AddCartItemSerializer(serializers.ModelSerializer):
    quantity = serializers.IntegerField(min_value=1, max_value=32767)

    class Meta:
        model = CartItem
        fields = ['id', 'food', 'quantity']

    @transaction.atomic
    def create(self, validated_data):
        cart_id = self.context['cart_pk']
        request = self.context['request']

        cart_queryset = Cart.objects.select_for_update().filter(
            is_active=True
        )

        if request.user.is_authenticated:
            cart_queryset = cart_queryset.filter(
                customer__user=request.user
            )
        else:
            guest_token = request.headers.get('X-Cart-Token')

            if not guest_token:
                raise serializers.ValidationError({
                    'cart': 'Cart token is required.'
                })

            cart_queryset = cart_queryset.filter(
                customer__isnull=True,
                guest_token=guest_token
            )

        cart = get_object_or_404(
            cart_queryset,
            pk=cart_id
        )

        food = validated_data['food']
        quantity = validated_data['quantity']

        cart_item = CartItem.objects.filter(
            cart=cart,
            food=food
        ).first()

        if cart_item:
            new_quantity = cart_item.quantity + quantity

            if new_quantity > 32767:
                raise serializers.ValidationError({
                    'quantity': 'تعداد نهایی از حد مجاز بیشتر است.'
                })

            cart_item.quantity = new_quantity
            cart_item.save(update_fields=['quantity'])

        else:
            cart_item = CartItem.objects.create(
                cart=cart,
                food=food,
                quantity=quantity
            )

        return cart_item


class CartFoodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Food
        fields = ['id', 'name', 'final_price']


class CartItemSerializer(serializers.ModelSerializer):
    food = CartFoodSerializer()
    item_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ['id', 'food', 'quantity', 'item_total',]

    @extend_schema_field(_DECIMAL_MONEY)
    def get_item_total(self, cart_item):
        return cart_item.quantity * cart_item.food.final_price


class CartSerializer(serializers.ModelSerializer):
    guest_token = serializers.CharField(read_only=True)
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    discount_amount = serializers.SerializerMethodField()
    total_price = serializers.SerializerMethodField()
    coupon_code = serializers.SerializerMethodField()
    coupon_notice = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ['id', 'guest_token', 'created_at', 'items', 'subtotal',
                  'discount_amount', 'total_price', 'coupon_code', 'coupon_notice']

    def _coupon_issue(self, cart):
        cache = getattr(self, '_coupon_issue_cache', None)
        if cache is None:
            cache = {}
            self._coupon_issue_cache = cache

        cache_key = cart.pk
        if cache_key not in cache:
            cache[cache_key] = attached_cart_coupon_issue(
                cart,
                self.get_subtotal(cart),
            )
        return cache[cache_key]

    @extend_schema_field(_DECIMAL_MONEY)
    def get_subtotal(self, cart):
        return sum(
            (item.quantity * item.food.final_price for item in cart.items.all()),
            Decimal('0')
        )

    @extend_schema_field(_DECIMAL_MONEY)
    def get_discount_amount(self, cart):
        if not cart.coupon or self._coupon_issue(cart):
            return Decimal('0')

        subtotal = self.get_subtotal(cart)
        coupon = cart.coupon

        if coupon.discount_type == Coupon.DISCOUNT_PERCENT:
            percent = min(coupon.discount, Decimal('100'))
            return (subtotal * percent / Decimal('100')).quantize(Decimal('0.01'))
        else:  # amount
            return min(max(coupon.discount, Decimal('0.00')), subtotal)

    @extend_schema_field(_DECIMAL_MONEY)
    def get_total_price(self, cart):
        subtotal = self.get_subtotal(cart)
        discount = self.get_discount_amount(cart)
        # Same payable rounding as checkout / Order.total_price.
        return round_order_total_toman(subtotal - discount)

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_coupon_code(self, cart):
        return cart.coupon.code if cart.coupon else None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_coupon_notice(self, cart):
        return self._coupon_issue(cart)


class OrderFoodItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Food
        fields = ['id', 'name']


class UpdateOrderSerializer(serializers.ModelSerializer):
    """
    Legacy admin PATCH body shape.

    Direct status updates are rejected by ``OrderViewset.partial_update``;
    unpaid cancellation must use ``POST /orders/{id}/cancel/``.
    """

    class Meta:
        model = Order
        fields = ['status']


class OrderItemSerializer(serializers.ModelSerializer):
    food = OrderFoodItemSerializer(read_only=True)
    item_total = serializers.SerializerMethodField()

    class Meta:
        model = OrderItem
        fields = [
            'id',
            'food',
            'quantity',
            'price',
            'item_total',
        ]

    @extend_schema_field(_DECIMAL_MONEY)
    def get_item_total(self, obj):
        return obj.quantity * obj.price


class OrderCustomerSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(source='user.first_name', read_only=True)
    last_name = serializers.CharField(source='user.last_name', read_only=True)
    email = serializers.EmailField(source='user.email', read_only=True)

    class Meta:
        model = Customer
        fields = [
            'id',
            'first_name',
            'last_name',
            'email',
        ]


class OrderForAdminSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    customer = OrderCustomerSerializer(read_only=True)
    coupon_code = serializers.CharField(source='coupon.code', read_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'customer',
            'items',
            'subtotal',
            'discount_amount',
            'total_price',
            'coupon_code',
            'status',
            'datetime_created',
        ]
        read_only_fields = fields


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    coupon_code = serializers.CharField(source='coupon.code', read_only=True)

    class Meta:
        model = Order
        fields = [
            'id',
            'items',
            'subtotal',
            'discount_amount',
            'total_price',
            'coupon_code',
            'status',
            'datetime_created',
        ]
        read_only_fields = fields


class OrderCreateSerializer(serializers.Serializer):
    cart_id = serializers.UUIDField()

    def validate_cart_id(self, cart_id):
        request = self.context['request']

        cart = Cart.objects.filter(
            id=cart_id,
            customer__user=request.user,
            is_active=True
        ).first()

        if cart is None:
            raise serializers.ValidationError('The cart is not valid.')

        return cart_id

    @transaction.atomic
    def create(self, validated_data):
        request = self.context['request']
        cart_id = validated_data['cart_id']

        cart = get_object_or_404(
            Cart.objects.select_for_update().filter(
                customer__user=request.user,
                is_active=True
            ),
            pk=cart_id
        )

        cart_items = list(
            CartItem.objects.filter(cart=cart).select_related('food')
        )

        if not cart_items:
            raise serializers.ValidationError('Your cart is empty.')

        unorderable = [
            item.food.name
            for item in cart_items
            if not food_is_orderable(item.food)
        ]
        if unorderable:
            names = '، '.join(unorderable)
            raise serializers.ValidationError(
                f'غذاهای زیر دیگر قابل سفارش نیستند: {names}'
            )

        customer = cart.customer
        address = (getattr(customer, 'address', None) or '').strip()
        if not address:
            raise serializers.ValidationError({
                'address': 'برای ثبت سفارش، آدرس تحویل باید ثبت شده باشد.',
            })

        subtotal = sum(
            (item.quantity * item.food.final_price for item in cart_items),
            Decimal('0.00')
        )

        coupon = cart.coupon
        discount_amount = Decimal('0.00')

        if coupon:
            now = timezone.now()

            if not coupon.active:
                raise serializers.ValidationError('This coupon is no longer active.')

            if coupon.start_date > now or coupon.expiration_date < now:
                raise serializers.ValidationError('This coupon is expired or not yet active.')

            if subtotal < coupon.minimum_purchase:
                raise serializers.ValidationError('Minimum purchase requirement is not met.')

            if customer_has_blocking_coupon_usage(coupon, cart.customer):
                raise serializers.ValidationError(
                    'This coupon has already been used or reserved.'
                )

            if coupon.max_usage > 0:
                if count_active_coupon_holds(coupon) >= coupon.max_usage:
                    raise serializers.ValidationError('ظرفیت کوپن پر شده است.')

            if coupon.discount_type == Coupon.DISCOUNT_PERCENT:
                percent = min(coupon.discount, Decimal('100'))
                discount_amount = (
                    subtotal * percent / Decimal('100')
                ).quantize(Decimal('0.01'))
            else:
                discount_amount = min(max(coupon.discount, Decimal('0.00')), subtotal)

        # Financial rule: payable total is whole tomans (ROUND_HALF_UP).
        total_price = round_order_total_toman(
            subtotal - discount_amount
        )

        order = Order.objects.create(
            customer=cart.customer,
            coupon=coupon,
            subtotal=subtotal,
            discount_amount=discount_amount,
            total_price=total_price
        )

        order_items = [
            OrderItem(
                order=order,
                food=item.food,
                quantity=item.quantity,
                price=item.food.final_price
            )
            for item in cart_items
        ]

        OrderItem.objects.bulk_create(order_items)

        if coupon:
            # Soft hold until payment succeeds or the order is canceled.
            reserve_coupon_for_order(
                coupon=coupon,
                customer=cart.customer,
                order=order,
            )

        cart.is_active = False
        cart.save(update_fields=['is_active', 'updated_at'])

        # Amount coupons may reduce the payable total to zero. Settle those
        # orders here so checkout does not leave an unpaid free order.
        if total_price <= 0:
            order = settle_free_order(order)

        return order
    