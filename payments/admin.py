from django.contrib import admin
from .models import Payment


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "order",
        "amount",
        "gateway",
        "status",
        "created_at",
        "verified_at",
    )

    list_filter = (
        "status",
        "gateway",
        "created_at",
    )

    search_fields = (
        "authority",
        "ref_id",
        "order__id",
    )

    readonly_fields = (
        "order",
        "amount",
        "gateway",
        "authority",
        "ref_id",
        "status",
        "created_at",
        "verified_at",
        "failure_message",
    )

    ordering = ("-created_at",)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False