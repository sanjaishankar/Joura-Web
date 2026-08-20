from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from app.models import (
    Address, Cart, CartItem, Category, ContactMessage, NewsletterSubscriber,
    Order, OrderItem, Product, ProductImage, Review, User, WishlistItem,
)


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("Extra Info", {"fields": ("phone", "date_of_birth", "profile_image")}),
    )


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "stock", "is_active", "is_featured", "is_best_seller")
    list_filter = ("category", "is_active", "is_featured", "is_best_seller")
    search_fields = ("name",)
    inlines = [ProductImageInline]


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "status", "total", "placed_at")
    list_filter = ("status", "payment_method", "delivery_method")
    search_fields = ("order_number", "user__username")
    inlines = [OrderItemInline]


admin.site.register(Category)
admin.site.register(Address)
admin.site.register(Review)
admin.site.register(Cart)
admin.site.register(CartItem)
admin.site.register(WishlistItem)
admin.site.register(NewsletterSubscriber)
admin.site.register(ContactMessage)