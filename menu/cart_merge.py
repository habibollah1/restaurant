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


def _customer_cart(customer):
    cart = (
        Cart.objects.select_for_update()
        .filter(customer=customer, is_active=True)
        .first()
    )
    if cart is not None:
        return cart

    try:
        return Cart.objects.create(customer=customer)
    except IntegrityError:
        return (
            Cart.objects.select_for_update()
            .get(customer=customer, is_active=True)
        )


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
