from functools import cached_property
from rest_framework import serializers
from django.utils.text import slugify

from .models import Cart, CartItem, Category, Coupon, Customer, Food, Comment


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



class BaseFoodSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source='category.name', read_only=True)
    short_description = serializers.SerializerMethodField()

    class Meta:
        model = Food
        fields = [
        'category_name',
        'id', 
        'name', 
        'short_description', 
        'price', 
        'final_price',
    ]


    def create(self, validated_data):
        validated_data['slug'] = slugify(validated_data['name'])
        return super().create(validated_data)


    def update(self, instance, validated_data):
        # Update the name and regenerate the slug if the name has changed
        if 'name' in validated_data:
            instance.name = validated_data['name']
            instance.slug = slugify(validated_data['name'])
        return super().update(instance, validated_data)
    
    def get_short_description(self, obj):
        if len(obj.description) > 100:
            return obj.description[:100] + '...'
        return obj.description

class FoodListSerializer(BaseFoodSerializer):
    pass


class FoodCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'name', 'body', 'datetime_created']


class FoodDetailSerializer(BaseFoodSerializer):
    category = CategorySerializer(read_only=True) 
    comments = FoodCommentSerializer(many=True, read_only=True)
    related_foods = FoodListSerializer(many=True, read_only=True)
    description= serializers.CharField()

    class Meta(BaseFoodSerializer.Meta):
        model = Food
        fields = BaseFoodSerializer.Meta.fields + [
            'category',
            'description', 
            'comments', 
            'related_foods', 
            'datetime_created', 
            'datetime_modified',
        ]
        fields.remove('short_description')
        fields.remove('category_name')   


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'first_name', 'last_name', 'phone_number', 'address', 'coordinates']


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'food', 'name', 'body', 'status', 'to', 'datetime_created']
        read_only_fields = ['status', 'datetime_created']
        

    def create(self, validated_data):
        return Comment.objects.create(food_id=self.context['food_pk'], **validated_data)
    

class CartItemSerializer(serializers.ModelSerializer):
    
    class Meta:
        model = CartItem
        fields = ['id', 'cart', 'food', 'quantity']
        read_only_fields = ['cart']


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    total_price = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ['id', 'created_at', 'items', 'total_price']

    def get_total_price(self, cart):
        return sum([item.quantity * item.food.final_price for item in cart.items.all()])



        