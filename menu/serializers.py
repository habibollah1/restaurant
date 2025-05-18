from rest_framework import serializers
from django.utils.text import slugify

from .models import Category, Coupon, Customer, Food, Comment


class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = ['id', 'code', 'discount', 'discount_type', 'active']



class CategorySerializer(serializers.ModelSerializer):
    num_of_foods = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = ['id', 'name', 'description', 'featured', 'num_of_foods']

    def get_num_of_foods(self, category):
        return category.foods.count()    


class FoodSerializer(serializers.ModelSerializer):
    class Meta:
        model = Food
        fields = ['category', 'id', 'name', 'description', 'price', 'final_price']


    def create(self, validated_data):
        validated_data['slug'] = slugify(validated_data['name'])
        return super().create(validated_data)


    def update(self, instance, validated_data):
        # Update the name and regenerate the slug if the name has changed
        if 'name' in validated_data:
            instance.name = validated_data['name']
            instance.slug = slugify(validated_data['name'])
        return super().update(instance, validated_data)


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = ['id', 'first_name', 'last_name', 'phone_number', 'address', 'coordinates']


class CommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Comment
        fields = ['id', 'food', 'name', 'body', 'status', 'to', 'datetime_created']
        

    def create(self, validated_data):
        food_pk = self.context['food_pk']
        return Comment.objects.create(food_pk=food_pk, **validated_data)
    