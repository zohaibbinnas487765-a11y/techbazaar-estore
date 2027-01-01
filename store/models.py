from decimal import Decimal
from django.conf import settings
from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)
    tagline = models.CharField(max_length=160, blank=True)
    color = models.CharField(max_length=20, default="#6d28d9")
    color2 = models.CharField(max_length=20, default="#db2777")

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "Categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("product_list") + f"?category={self.slug}"


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="products")
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, blank=True)
    description = models.TextField()
    price = models.DecimalField(max_digits=10, decimal_places=0, help_text="Selling price in PKR")
    old_price = models.DecimalField(max_digits=10, decimal_places=0, null=True, blank=True,
                                    help_text="Original price in PKR if on sale (must be higher than price)")
    stock = models.PositiveIntegerField(default=20)
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=Decimal("4.5"))
    reviews_count = models.PositiveIntegerField(default=0)
    featured = models.BooleanField(default=False)
    color = models.CharField(max_length=20, default="#2563eb")
    color2 = models.CharField(max_length=20, default="#06b6d4")
    badge = models.CharField(max_length=40, blank=True, help_text="e.g. Best Seller, New Arrival")
    image = models.CharField(max_length=200, blank=True, help_text="Static path of product photo, e.g. store/img/products/smart-watch.jpg")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-featured", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("product_detail", args=[self.slug])

    @property
    def on_sale(self):
        return bool(self.old_price and self.old_price > self.price)

    @property
    def discount_percent(self):
        if not self.on_sale:
            return 0
        return int(round((1 - (self.price / self.old_price)) * 100))

    @property
    def saving(self):
        return (self.old_price - self.price) if self.on_sale else Decimal("0")

    @property
    def stock_status(self):
        if self.stock <= 0:
            return "Out of Stock"
        if self.stock <= 5:
            return f"Only {self.stock} left"
        return "In Stock"

    @property
    def initials(self):
        words = [w for w in self.name.split() if w[0].isalnum()]
        return "".join(w[0] for w in words[:2]).upper()


class Order(models.Model):
    STATUS_CHOICES = [("pending", "Pending"), ("confirmed", "Confirmed"),
                      ("shipped", "Shipped"), ("delivered", "Delivered"), ("cancelled", "Cancelled")]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="orders")
    order_number = models.CharField(max_length=20, unique=True, editable=False)
    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=20)
    email = models.EmailField(blank=True)
    address = models.TextField()
    city = models.CharField(max_length=80)
    payment_method = models.CharField(max_length=30, default="Cash on Delivery")
    subtotal = models.DecimalField(max_digits=12, decimal_places=0)
    coupon_code = models.CharField(max_length=40, blank=True)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    delivery_fee = models.DecimalField(max_digits=10, decimal_places=0)
    total = models.DecimalField(max_digits=12, decimal_places=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.order_number} - {self.full_name} - Rs {self.total}"


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True)
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=0)
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        return self.unit_price * self.quantity

    def __str__(self):
        return f"{self.product_name} x {self.quantity}"


class WishlistItem(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="wishlisted_by")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product")
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.user} ♥ {self.product}"


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reviews")
    rating = models.PositiveSmallIntegerField()  # 1-5, validated in form
    title = models.CharField(max_length=120)
    body = models.TextField()
    is_sample = models.BooleanField(default=False, help_text="Seeded sample review")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        unique_together = ("product", "user")

    def __str__(self):
        return f"{self.rating}★ {self.product} by {self.user}"


class Coupon(models.Model):
    code = models.CharField(max_length=40, unique=True)
    percent_off = models.PositiveSmallIntegerField(help_text="e.g. 10 for 10% off")
    active = models.BooleanField(default=True)
    min_subtotal = models.DecimalField(max_digits=12, decimal_places=0, default=0)
    valid_until = models.DateField(null=True, blank=True)

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def is_valid_for(self, subtotal):
        from django.utils import timezone
        if not self.active or not (1 <= self.percent_off <= 90):
            return False, "This coupon code is not valid."
        if self.valid_until and self.valid_until < timezone.localdate():
            return False, "This coupon code has expired."
        if subtotal < self.min_subtotal:
            return False, f"This coupon needs a minimum order of Rs {self.min_subtotal:.0f}."
        return True, ""

    def __str__(self):
        return f"{self.code} ({self.percent_off}% off)"


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    subject = models.CharField(max_length=160)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.subject} — {self.name}"


class NewsletterSubscriber(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.email
