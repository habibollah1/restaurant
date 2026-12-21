import secrets
from django.db import models, IntegrityError, transaction
from uuid import uuid4
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
from decimal import Decimal
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True, allow_unicode=True)
    featured = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        self.slug = self._build_unique_slug()
        update_fields = kwargs.get('update_fields')
        if update_fields is not None:
            update_fields = set(update_fields)
            update_fields.add('slug')
            kwargs['update_fields'] = update_fields
        super().save(*args, **kwargs)

    def _build_unique_slug(self):
        provided = slugify((self.slug or '').strip(), allow_unicode=True)
        base = provided or slugify(self.name, allow_unicode=True) or 'category'
        slug = base[:100]
        suffix = 2
        existing = Category.objects.all()
        if self.pk:
            existing = existing.exclude(pk=self.pk)

        while existing.filter(slug=slug).exists():
            suffix_text = f'-{suffix}'
            slug = f'{base[:100 - len(suffix_text)]}{suffix_text}'
            suffix += 1

        return slug

    def __str__(self):
        return self.name


class Food(models.Model):
    category = models.ForeignKey(Category, models.PROTECT, related_name='foods')
    name = models.CharField(max_length=225)
    description = models.TextField()
    price = models.DecimalField(max_digits=20, decimal_places=2,
                        validators=[MinValueValidator(Decimal('0.01'))])
    final_price = models.DecimalField(max_digits=20, decimal_places=2, editable=False,
                        validators=[MinValueValidator(Decimal('0.00'))])
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=0,
    validators=[
        MinValueValidator(0),
        MaxValueValidator(100)
    ])
    slug = models.SlugField(max_length=100, null=True, blank=True)
    related_foods = models.ManyToManyField('self', blank=True)
    datetime_created = models.DateTimeField(auto_now_add=True)
    datetime_modified = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if self.discount_percent > 0:
            discount = self.price * self.discount_percent / Decimal('100')
            self.final_price = (self.price - discount).quantize(Decimal('0.01'))
        else:
            self.final_price = self.price

        update_fields = kwargs.get('update_fields')

        if update_fields is not None:
            update_fields = set(update_fields)
            if {'price', 'discount_percent'} & update_fields:
                update_fields.add('final_price')
            kwargs['update_fields'] = update_fields

        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Coupon(models.Model):
    DISCOUNT_PERCENT = 'percent'
    DISCOUNT_AMOUNT = 'amount'

    DISCOUNT_TYPES = [
        (DISCOUNT_PERCENT, 'Percentage'),
        (DISCOUNT_AMOUNT, 'Fixed Amount'),
]
    code = models.CharField(max_length=100, db_index=True, unique=True, blank=True)
    discount = models.DecimalField(
        max_digits=20,
        decimal_places=2,
        validators=[MinValueValidator(Decimal('0.00'))],
    )
    discount_type = models.CharField(max_length=100, choices=DISCOUNT_TYPES)
    start_date = models.DateTimeField(default=timezone.now)
    expiration_date = models.DateTimeField()
    minimum_purchase = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    max_usage = models.IntegerField(default=0)
    active = models.BooleanField(default=True)

    def generate_code(self):
        alphabet = '0123456789ABCDEFGHIJKLMNPQRSTUVWXZ'
        return ''.join(secrets.choice(alphabet) for _ in range(10))

    def save(self, *args, **kwargs):
        if self.pk or self.code:
            return super().save(*args, **kwargs)

        for _ in range(5):
            self.code = self.generate_code()

            try:
                with transaction.atomic():
                    return super().save(*args, **kwargs)

            except IntegrityError:
                if Coupon.objects.filter(code=self.code).exists():
                    self.code = None
                    continue

                raise

        raise IntegrityError("Could not generate a unique coupon code.")

    def __str__(self):
        return f"Coupon {self.code}: {self.discount} {self.discount_type}"


class CouponUsage(models.Model):
    class Status(models.TextChoices):
        RESERVED = "reserved", "Reserved"
        CONSUMED = "consumed", "Consumed"

    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name='usages')
    customer = models.ForeignKey('Customer', on_delete=models.CASCADE, related_name='coupon_usages')
    used_at = models.DateTimeField(auto_now_add=True)
    order = models.ForeignKey('Order', on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.RESERVED,
        db_index=True,
    )
    consumed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = [['coupon', 'customer']]
        indexes = [
            models.Index(fields=['coupon', 'status']),
        ]

    def __str__(self):
        return f"{self.customer} - {self.coupon.code} ({self.status})"


class Customer(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    address = models.CharField(max_length=500)
    coordinates = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.address}"


class Comment(models.Model):
    COMMENT_STATUS_APPROVED = 'a'
    COMMENT_STATUS_NOT_APPROVED = 'n'
    COMMENT_STATUS_WAITING = 'w'

    STATUS_CHOICES = [
        (COMMENT_STATUS_APPROVED, 'Approved'),
        (COMMENT_STATUS_NOT_APPROVED, 'Not Approved'),
        (COMMENT_STATUS_WAITING, 'Waiting'),
    ]

    food = models.ForeignKey(Food, models.CASCADE, related_name='comments')
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
                             related_name='comments', blank=True, null=True)
    name = models.CharField(max_length=100)
    body = models.TextField()
    status = models.CharField(max_length=2, choices=STATUS_CHOICES, default=COMMENT_STATUS_WAITING)
    to = models.ForeignKey('self', on_delete=models.SET_NULL, related_name='replies', blank=True, null=True)
    datetime_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class Order(models.Model):
    STATUS_ORDER_PAID = 'p'
    STATUS_ORDER_UNPAID = 'u'
    STATUS_ORDER_CANCELED = 'C'

    ORDER_STATUS = [
        (STATUS_ORDER_PAID, 'Paid'),
        (STATUS_ORDER_UNPAID, 'UnPaid'),
        (STATUS_ORDER_CANCELED, 'Canceled'),
    ]

    customer = models.ForeignKey(Customer, on_delete=models.PROTECT, related_name='orders')
    subtotal = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    discount_amount = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    total_price = models.DecimalField(max_digits=20,decimal_places=2, default=0)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    datetime_created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=2, choices=ORDER_STATUS, default=STATUS_ORDER_UNPAID)



class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    food = models.ForeignKey(Food, on_delete=models.PROTECT, related_name='order_items')
    quantity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])
    price = models.DecimalField(max_digits=20, decimal_places=2)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['order', 'food'],
                name='unique_food_per_order'
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name='order_item_quantity_gte_1'
            ),
        ]

    def __str__(self):
        return f"{self.food.name} x {self.quantity}"


class Cart(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    guest_token = models.CharField(max_length=64, unique=True, null=True,
                                   blank=True, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE,
                                 related_name='carts', null=True, blank=True)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL,
                                null=True, blank=True, related_name='carts')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['customer'],
                condition=models.Q(
                    is_active=True,
                    customer__isnull=False
                ),
                name='unique_active_cart_per_customer'
            )
        ]

    def save(self, *args, **kwargs):
        if self.customer_id is None and not self.guest_token:
            self.guest_token = secrets.token_urlsafe(32)

        super().save(*args, **kwargs)

    def __str__(self):
        if self.customer:
            return f"Cart {self.id} - Customer {self.customer_id}"

        return f"Guest Cart {self.id}"


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    food = models.ForeignKey(Food, on_delete=models.PROTECT, related_name='cart_items')
    quantity = models.PositiveSmallIntegerField(validators=[MinValueValidator(1)])

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['cart', 'food'],
                name='unique_food_per_cart'
            ),
            models.CheckConstraint(
                condition=models.Q(quantity__gte=1),
                name='cart_item_quantity_gte_1'
            )
        ]


    def __str__(self):
        return f"{self.food.name} x {self.quantity}"
