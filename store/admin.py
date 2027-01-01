from django.contrib import admin
from .models import Category, Order, OrderItem, Product


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "slug"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ["name", "category", "price", "old_price", "discount_percent_display", "stock", "featured"]
    list_filter = ["category", "featured"]
    search_fields = ["name", "description"]
    prepopulated_fields = {"slug": ("name",)}
    list_editable = ["price", "old_price", "stock", "featured"]

    @admin.display(description="Discount")
    def discount_percent_display(self, obj):
        return f"{obj.discount_percent}% OFF" if obj.on_sale else "-"


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ["product_name", "unit_price", "quantity"]


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ["order_number", "full_name", "city", "phone", "total", "status", "created_at"]
    list_filter = ["status", "city"]
    search_fields = ["order_number", "full_name", "phone"]
    inlines = [OrderItemInline]


from .models import ContactMessage, Coupon, NewsletterSubscriber, Review, WishlistItem


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ["code", "percent_off", "active", "min_subtotal", "valid_until"]
    list_editable = ["percent_off", "active"]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ["product", "user", "rating", "title", "is_sample", "created_at"]
    list_filter = ["rating", "is_sample"]


@admin.register(WishlistItem)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ["user", "product", "created_at"]


@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ["subject", "name", "email", "is_read", "created_at"]
    list_filter = ["is_read"]
    search_fields = ["subject", "name", "email", "message"]


@admin.register(NewsletterSubscriber)
class NewsletterAdmin(admin.ModelAdmin):
    list_display = ["email", "created_at"]
    search_fields = ["email"]
