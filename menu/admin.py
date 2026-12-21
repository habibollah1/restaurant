from django.contrib import admin
from django.core.exceptions import PermissionDenied
from django.db.models import Count
from django.urls import reverse
from django.utils.html import format_html
from django.utils.http import urlencode

from .models import Cart, CartItem, Category, Coupon, Customer,Comment, Food, Order, OrderItem


class CommentInline(admin.TabularInline):
    model = Comment
    fields = ['id', 'food', 'name', 'body', 'status', 'to']
    extra = 1



@admin.register(Food)
class FoodAdmin(admin.ModelAdmin):
    list_display = ['id', 'category', 'name', 'short_description', 'price', 'final_price', 'discount_percent', 'num_of_comments', 'datetime_created']
    list_filter = ['datetime_created', 'price' ]
    search_fields = ['name', 'category__name']
    list_select_related = ['category']
    prepopulated_fields = {'slug': ['name']}
    inlines = [CommentInline]

    def short_description(self, obj):
        if len(obj.description) > 50:
            return obj.description[:50]
        return obj.description

    def get_queryset(self, request):
        return super().get_queryset(request).prefetch_related(
            'comments'
            ).annotate(comments_count=Count('comments'))


    @admin.display(description='# comments', ordering='comments_count')
    def num_of_comments(self, food):
        url = (
                reverse('admin:menu_comment_changelist')
                + '?'
                + urlencode({
            'food__id': food.id,
        })
        )
        return format_html('<a href="{}">{}</a>', url, food.comments_count)



@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'name', 'description', 'slug', 'featured']
    prepopulated_fields = {'slug': ['name']}


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ['id', 'code', 'discount', 'discount_type', 'active']


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'email', 'address']

    def first_name(self, customer):
        return customer.user.first_name

    def last_name(self, customer):
        return customer.user.last_name

    def email(self, customer):
        return customer.user.email



@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'food', 'name', 'body', 'status', 'to', 'datetime_created']
    list_editable = ['status']
    list_per_page = 10
    autocomplete_fields = ['food']


class OrderItemInline(admin.TabularInline):
    """
    Snapshot items are financial records. Staff can inspect them here, but
    cannot add, remove, or rewrite quantity/price from the order page.
    """

    model = OrderItem
    extra = 0
    can_delete = False
    fields = ['id', 'food', 'quantity', 'price']
    readonly_fields = ['id', 'food', 'quantity', 'price']

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    """
    Order status must not be edited freely here.

    Unpaid cancellation goes through ``POST /orders/{id}/cancel/`` /
    ``menu.order_status.cancel_order``. Paid settlement is payment-only.
    Financial snapshot fields stay read-only so Admin edits cannot desync
    Order, OrderItem, and Payment amounts. Customer ownership is also
    read-only so staff cannot reassign an order after checkout.
    """

    list_display = ['id', 'customer', 'datetime_created', 'status']
    readonly_fields = [
        'customer',
        'status',
        'subtotal',
        'discount_amount',
        'total_price',
        'coupon',
        'datetime_created',
    ]
    inlines = [OrderItemInline]

    def has_delete_permission(self, request, obj=None):
        if obj is not None and obj.payments.exists():
            return False
        return super().has_delete_permission(request, obj)

    def delete_model(self, request, obj):
        if obj.payments.exists():
            raise PermissionDenied(
                "Orders with payment records cannot be deleted."
            )
        super().delete_model(request, obj)

    def delete_queryset(self, request, queryset):
        if queryset.filter(payments__isnull=False).distinct().exists():
            raise PermissionDenied(
                "Orders with payment records cannot be deleted."
            )
        super().delete_queryset(request, queryset)


@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'order', 'food', 'quantity', 'price']
    readonly_fields = ['order', 'food', 'quantity', 'price']

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class CartItemInline(admin.TabularInline):
    model = CartItem
    fields = ['id', 'food', 'quantity']
    extra = 1


@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ['id', 'created_at']
    inlines = [CartItemInline]


@admin.register(CartItem)
class CArtItemAdmin(admin.ModelAdmin):
    list_display = ['id', 'cart', 'food', 'quantity']
