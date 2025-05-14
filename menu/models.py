from django.db import models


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
    

class Coupen(models.Model):
    code = models.CharField(max_length=100, unique=True)
    discount = models.DecimalField(max_digits=20, decimal_places=2)
    discount_type = models.CharField(max_length=100) # percent or amount
    active = models.BooleanField(default=True)


class Customer(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    phone_number = models.CharField(max_length=100)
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
    coupen = models.ForeignKey(Coupen, on_delete=models.SET_NULL, blank=True, null=True)

    class Meta:
        unique_together = [['order', 'food']]

class Cart(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)


class CartItem(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    food = models.ForeignKey(Food, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.PositiveSmallIntegerField()

    class Meta:
        unique_together = [['cart', 'food']]



