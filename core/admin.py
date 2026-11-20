from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.core.exceptions import ObjectDoesNotExist

from menu.models import Customer

from .models import CustomUser


class CustomerInline(admin.StackedInline):
    """
    Optional one-to-one profile on the user admin.

    An empty extra form is not saved, so a user can exist without a customer.
    Address stays required whenever a customer row is actually submitted.
    """

    model = Customer
    fields = ("address", "coordinates")
    extra = 0
    min_num = 0
    max_num = 1
    verbose_name = "مشتری"
    verbose_name_plural = "مشتری"

    def get_extra(self, request, obj=None, **kwargs):
        if obj is None or obj.pk is None:
            return 1
        try:
            obj.customer
        except ObjectDoesNotExist:
            return 1
        return 0


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    inlines = (CustomerInline,)
    add_fieldsets = (
        (
            None,
            {
                "classes": ("wide",),
                "fields": ("username", "email", "password1", "password2"),
            },
        ),
    )
