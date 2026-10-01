import random
from django.db import models, IntegrityError
from uuid import uuid4
from django.conf import settings


class Category(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True, null=True)
    slug = models.SlugField(max_length=100, blank=True, null=True)
    featured = models.BooleanField(default=False)

    def __str__(self):
        return self.name


class Food(models.Model):
    category = models.ForeignKey(Category, models.PROTECT, related_name='foods')
    name = models.CharField(max_length=225)
    description = models.TextField()
    price = models.DecimalField(max_digits=20, decimal_places=2)
    final_price = models.DecimalField(max_digits=20, decimal_places=2)
    slug = models.SlugField(max_length=100, null=True, blank=True)
    related_foods = models.ManyToManyField('self', blank=True)
    datetime_created = models.DateTimeField(auto_now_add=True)
    datetime_modified = models.DateTimeField(auto_now=True)


    def __str__(self):
        return self.name
    

class Coupon(models.Model):
    code = models.CharField(max_length=100, db_index=True, unique=True)
    discount = models.DecimalField(max_digits=20, decimal_places=2)
    discount_type = models.CharField(max_length=100)  # percent or amount
    expiration_date = models.DateTimeField()  
    minimum_purchase = models.DecimalField(max_digits=20, decimal_places=2, default=0)
    usage_count = models.IntegerField(default=0)
    active = models.BooleanField(default=True)

    def generate_code(self):
        return ''.join(random.choice('0123456789ABCDEFGHIJKLMNPQRSTUVWXZ') for _ in range(10))

    def save(self, *args, **kwargs):
        """ Generate a unique code on first save """
        if not self.pk:  # Only generate code if this is a new instance
            while True:
                self.code = self.generate_code()
                try:
                    super(Coupon, self).save(*args, **kwargs)
                    break  # Exit loop if save is successful
                except IntegrityError:
                    continue  # Retry if code is not unique
        else:
            super(Coupon, self).save(*args, **kwargs)

    def __str__(self):
        return f"Coupon {self.code}: {self.discount} {self.discount_type}"


class Customer(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    address = models.CharField(max_length=100)
    coordinates = models.CharField(max_length=100, blank=True, null=True)

    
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
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, 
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
    datetime_created = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=2, choices=ORDER_STATUS, default=STATUS_ORDER_UNPAID)



class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name='items')
    food = models.ForeignKey(Food, on_delete=models.PROTECT, related_name='foods')
    quantity = models.PositiveSmallIntegerField()
    price = models.DecimalField(max_digits=20, decimal_places=2)
    coupon = models.ForeignKey(Coupon, on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        unique_together = [['order', 'food']]


class Cart(models.Model):
    id =  models.UUIDField(primary_key=True, default=uuid4, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, 
                                 related_name='carts', blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['-created_at']
    

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.PositiveSmallIntegerField()

    class Meta:
        unique_together = [['cart', 'food']]



