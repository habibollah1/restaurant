# from djoser.serializers import UserCreateSerializer as DjoserUserCreateSerializer
# from djoser.serializers import UserSerializer as DjoserUserSerializer
from django.db import transaction
from rest_framework import serializers
from djoser.serializers import UserCreateSerializer as DjoserUserCreateSerializer
from djoser.serializers import UserSerializer as DjoserUserSerializer

from menu.models import Customer

   
class UserCreateSerializer(DjoserUserCreateSerializer):
    address = serializers.CharField(
        max_length=100,
        write_only=True
    )

    class Meta(DjoserUserCreateSerializer.Meta):
        fields = [
            'id',
            'username',
            'password',
            'email',
            'first_name',
            'last_name',
            'address',
        ]

    def validate(self, attrs):
        address = attrs.pop('address')
        attrs = super().validate(attrs)
        attrs['address'] = address
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        address = validated_data.pop('address')
        user = super().create(validated_data)
        Customer.objects.create(user=user, address=address)
        return user


class UserSerializer(DjoserUserSerializer):

    class Meta(DjoserUserSerializer.Meta):
        fields = [
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
        ]

    def get_address(self, obj):
        try:
            return obj.customer.address
        except Customer.DoesNotExist:
            return None
