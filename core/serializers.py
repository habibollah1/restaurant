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

    @transaction.atomic
    def create(self, validated_data):
        address = validated_data.pop('address')

        user = self.Meta.model.objects.create_user(
            **validated_data
        )

        Customer.objects.create(
            user=user,
            address=address
        )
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
