from django.shortcuts import get_object_or_404
from rest_framework import serializers
from django.utils.text import slugify
from django.db import transaction

from .models import Cart, CartItem, Category, Coupon, Customer, Food, Comment, Order, OrderItem


class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = [  
        'id',
        'code',
        'discount', 
        'discount_type', 
        'expiration_date', 
        'minimum_purchase',
        'active'
    ]


class CategorySerializer(serializers.ModelSerializer):
    foods_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'featured', 'foods_count']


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

    def create(self, validated_data):
        validated_data['slug'] = slugify(validated_data['name'])
        validated_data['final_price'] = validated_data['price']
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if 'name' in validated_data:
            instance.name = validated_data['name']
            instance.slug = slugify(validated_data['name'])

        if 'price' in validated_data:
            instance.final_price = validated_data['price']

        return super().update(instance, validated_data)
    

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

        if data.get('description') and len(data['description']) > 100:
            data['description'] = data['description'][:100] + '...'

        return data


class FoodCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'name', 'body', 'datetime_created']


class FoodDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    comments = FoodCommentSerializer(many=True, read_only=True)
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
            'comments',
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
            'name',
            'body',
            'to',
            'datetime_created',
            'replies'
        ]
        read_only_fields = ['datetime_created']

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
    class Meta:
        model = CartItem
        fields = ['quantity']


class AddCartItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = CartItem
        fields = ['id', 'food', 'quantity']

    def create(self, validated_data):
        cart_id = self.context['cart_pk']

        food = validated_data.get('food') 
        quantity = validated_data.get('quantity')
        
        try:
            cart_item = CartItem.objects.get(cart_id=cart_id, food_id=food.id)
            cart_item.quantity += quantity
            cart_item.save()
        except CartItem.DoesNotExist:
            cart_item = CartItem.objects.create(cart_id=cart_id, **validated_data)

        self.instance = cart_item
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
        read_only_fields = ['cart']

    def get_item_total(self, cart_item):
        return cart_item.quantity * cart_item.food.final_price
    

class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ['id', 'created_at', 'items', 'total_price']

    def get_total_price(self, cart):
        return sum([item.quantity * item.food.final_price for item in cart.items.all()])
    

class OrderFoodItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Food
        fields = ['name', 'price']


class UpdateOrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ['status']
        

class OrderItemSerializer(serializers.ModelSerializer):
    food = OrderFoodItemSerializer()

    class Meta:
        model = OrderItem
        fields = ['id', 'food', 'quantity', 'price']


class OrderCustomerSerializer(serializers.ModelSerializer):
    first_name = serializers.CharField(max_length=100, source='user.first_name')
    last_name = serializers.CharField(max_length=100, source='user.last_name')
    email = serializers.EmailField(source='user.email')
    class Meta:
        model = Customer
        fields = ['first_name', 'last_name', 'email',]


class OrderForAdminSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(read_only=True, many=True)
    customer = OrderCustomerSerializer()

    class Meta:
        model = Order
        fields = ['customer','items']

        
class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(read_only=True, many=True)
    total_price = serializers.SerializerMethodField()
    
    class Meta:
        model = Order
        fields = ['id', 'items', 'total_price']

    def get_total_price(self, orders):
        return sum([order.quantity * order.price for order in orders.items.all()])


class OrderCreateSerializer(serializers.Serializer):
    cart_id = serializers.UUIDField()
        
    def validate_cart_id(self, cart_id):

        request = self.context.get('request')
        if not request:
            raise serializers.ValidationError('Request context is missing')
        
        if not Cart.objects.filter(id=cart_id, customer__user=request.user, is_active=True
            ).exists():
            raise serializers.ValidationError('The cart is not valid')
        
        if CartItem.objects.filter(cart_id=cart_id).count() == 0:
            raise serializers.ValidationError('Your cart is empty. Please add some food to it first!')
        
        return cart_id

    def save(self, **kwargs):
        with transaction.atomic():
            cart_id = self.validated_data['cart_id']
            request = self.context.get('request')
            
            cart = Cart.objects.select_related('customer').get(
                id=cart_id,
                customer__user=request.user,
                is_active=True
            )
            
            order = Order.objects.create(customer=cart.customer)
    
            cart_items = CartItem.objects.select_related('food').filter(cart=cart)
            order_items = [
                OrderItem(
                    order=order,
                    food=cart_item.food,
                    quantity=cart_item.quantity,
                    price=cart_item.food.price,
                ) for cart_item in cart_items
            ]
            
            OrderItem.objects.bulk_create(order_items)
            
            cart.is_active = False
            cart.save()
            
            return order 
        