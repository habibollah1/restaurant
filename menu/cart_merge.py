from django.db import IntegrityError, transaction

from .models import Cart, CartItem, Customer, Food

MAX_CART_QUANTITY = 32767


class GuestCartMergeError(Exception):
    def __init__(self, message, status_code):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def food_is_orderable(food):
    """
    The catalog has no separate stock flag. A food can be ordered when it
    still exists and has a usable payable price.
    """
    if food is None:
        return False
    if food.final_price is None or food.price is None:
        return False
    return food.final_price >= 0 and food.price > 0


def _merge_cart_items(primary, extra):
    extra_items = list(
        CartItem.objects.select_for_update().filter(cart=extra)
    )
    for item in extra_items:
        existing = (
            CartItem.objects.select_for_update()
            .filter(cart=primary, food_id=item.food_id)
            .first()
        )
        merged_quantity = (existing.quantity if existing else 0) + item.quantity
        if merged_quantity > MAX_CART_QUANTITY:
            merged_quantity = MAX_CART_QUANTITY

        if existing:
            if existing.quantity != merged_quantity:
                existing.quantity = merged_quantity
                existing.save(update_fields=['quantity'])
        else:
            CartItem.objects.create(
                cart=primary,
                food_id=item.food_id,
                quantity=merged_quantity,
            )

    CartItem.objects.filter(cart=extra).delete()


def _consolidate_duplicate_active_carts(primary, extras):
    """
    Keep one active cart when MySQL did not enforce the conditional unique.
    Extra carts are deactivated after their items move to the kept cart.
    """
    for extra in extras:
        extra = Cart.objects.select_for_update().get(pk=extra.pk)
        _merge_cart_items(primary, extra)
        if primary.coupon_id is None and extra.coupon_id:
            primary.coupon_id = extra.coupon_id
            primary.save(update_fields=['coupon', 'updated_at'])
        extra.is_active = False
        extra.save(update_fields=['is_active', 'updated_at'])


@transaction.atomic
def get_or_create_active_customer_cart(customer):
    """
    Return the customer's single active cart, creating it if needed.

    MySQL ignores Cart.unique_active_cart_per_customer, so creation is
    serialized by locking the customer row.
    """
    locked_customer = Customer.objects.select_for_update().get(pk=customer.pk)
    carts = list(
        Cart.objects.select_for_update()
        .filter(customer=locked_customer, is_active=True)
        .order_by('-created_at')
    )

    if not carts:
        try:
            return Cart.objects.create(customer=locked_customer)
        except IntegrityError:
            cart = (
                Cart.objects.select_for_update()
                .filter(customer=locked_customer, is_active=True)
                .order_by('-created_at')
                .first()
            )
            if cart is None:
                raise
            return cart

    primary = carts[0]
    if len(carts) > 1:
        _consolidate_duplicate_active_carts(primary, carts[1:])
    return primary


def _customer_cart(customer):
    return get_or_create_active_customer_cart(customer)


def _notice(food, code, message):
    return {
        'food_id': getattr(food, 'id', None),
        'food_name': getattr(food, 'name', ''),
        'code': code,
        'message': message,
    }


@transaction.atomic
def merge_guest_cart(*, user, guest_token, cart_id=None):
    if not guest_token:
        raise GuestCartMergeError('توکن سبد مهمان لازم است.', 400)

    customer = Customer.objects.select_for_update().filter(user=user).first()
    if customer is None:
        raise GuestCartMergeError('پروفایل مشتری برای این حساب یافت نشد.', 404)

    guest_cart = (
        Cart.objects.select_for_update()
        .filter(guest_token=guest_token)
        .first()
    )
    if guest_cart is None:
        raise GuestCartMergeError('سبد مهمان پیدا نشد.', 404)

    if cart_id is not None and str(guest_cart.id) != str(cart_id):
        raise GuestCartMergeError('سبد مهمان پیدا نشد.', 404)

    if guest_cart.customer_id is not None:
        if (
            guest_cart.customer_id == customer.id
            and not guest_cart.is_active
        ):
            return {
                'cart': _customer_cart(customer),
                'already_merged': True,
                'notices': [],
            }
        raise GuestCartMergeError('سبد مهمان پیدا نشد.', 404)

    if not guest_cart.is_active:
        raise GuestCartMergeError('سبد مهمان پیدا نشد.', 404)

    customer_cart = _customer_cart(customer)
    notices = []

    guest_items = list(
        CartItem.objects.select_for_update().filter(cart=guest_cart)
    )
    foods = Food.objects.in_bulk([item.food_id for item in guest_items])

    for item in guest_items:
        food = foods.get(item.food_id)
        if not food_is_orderable(food):
            food_name = food.name if food is not None else 'این غذا'
            notices.append(
                _notice(
                    food,
                    'unavailable',
                    f'«{food_name}» دیگر قابل سفارش نیست و به سبد منتقل نشد.',
                )
            )
            continue

        existing = (
            CartItem.objects.select_for_update()
            .filter(cart=customer_cart, food=food)
            .first()
        )
        current_quantity = existing.quantity if existing else 0
        merged_quantity = current_quantity + item.quantity

        if merged_quantity > MAX_CART_QUANTITY:
            merged_quantity = MAX_CART_QUANTITY
            notices.append(
                _notice(
                    food,
                    'quantity_capped',
                    f'تعداد «{food.name}» به حداکثر مجاز کاهش یافت.',
                )
            )

        if existing:
            if existing.quantity != merged_quantity:
                existing.quantity = merged_quantity
                existing.save(update_fields=['quantity'])
        else:
            CartItem.objects.create(
                cart=customer_cart,
                food=food,
                quantity=merged_quantity,
            )

    CartItem.objects.filter(cart=guest_cart).delete()
    guest_cart.customer = customer
    guest_cart.is_active = False
    guest_cart.save(update_fields=['customer', 'is_active', 'updated_at'])

    return {
        'cart': customer_cart,
        'already_merged': False,
        'notices': notices,
    }
