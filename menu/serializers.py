from rest_framework import serializers

from .models import Category, Coupen, Customer, Food, Comment


class CoupenSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupen
        fields = ['id', 'code', 'discount', 'discount_type', 'active']



class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'featured']


class FoodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Food
        fields = ['category', 'id', 'name', 'description', 'price', 'final_price']


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'first_name', 'last_name', 'phone_number', 'address', 'coordinates']

class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'food', 'name', 'body', 'status', 'to', 'datetime_created']
        