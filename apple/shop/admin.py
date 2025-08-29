from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import Category, Product, Cart, CartItem, Order, OrderItem, Review, Photo


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0  
    fields = ('product', 'quantity', 'price', 'get_total')
    readonly_fields = ('get_total',)

    def get_total(self, obj):
        return obj.price * obj.quantity
    get_total.short_description = 'Сума'


class CartItemInline(admin.TabularInline):
    model = CartItem
    extra = 0
    fields = ('product', 'quantity', 'get_subtotal')
    readonly_fields = ('get_subtotal',)

    def get_subtotal(self, obj):
        return obj.product.price * obj.quantity
    get_subtotal.short_description = 'Підсумок'


class PhotoInline(admin.TabularInline):
    model = Photo
    extra = 1 
    fields = ('photo',)  
    readonly_fields = ()

# Адмінка для Review
@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'created_at')
    list_filter = ('rating', 'created_at')
    search_fields = ('product__name', 'user__username', 'comment')
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

# Адмінка для Category
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'get_product_count')
    list_filter = ('name',)
    search_fields = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ('get_product_count',)

    def get_product_count(self, obj):
        return obj.products.count()
    get_product_count.short_description = 'Кількість продуктів'

# Адмінка для Product
@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'price', 'stock', 'available', 'created_at')
    list_filter = ('available', 'category', 'created_at')
    search_fields = ('name', 'description')
    prepopulated_fields = {'slug': ('name',)}
    fields = ('category', 'name', 'slug', 'description', 'price', 'stock', 'available', 'image', 'image_url', 'search_index')
    readonly_fields = ('created_at', 'updated_at', 'image_url_display')
    inlines = [PhotoInline]  

    def image_url_display(self, obj):
        if obj.image_url:
            return format_html('<a href="{}" target="_blank">Переглянути URL</a>', obj.image_url)
        return "Не вказано"
    image_url_display.short_description = 'URL зображення'

    def save_model(self, request, obj, form, change):
        if not obj.slug:
            obj.slug = obj.name.lower().replace(' ', '-')
        super().save_model(request, obj, form, change)

# Адмінка для Cart
@admin.register(Cart)
class CartAdmin(admin.ModelAdmin):
    list_display = ('user', 'created_at', 'get_item_count', 'get_total')
    list_filter = ('created_at',)
    inlines = [CartItemInline]
    readonly_fields = ('created_at', 'get_item_count', 'get_total')

    def get_item_count(self, obj):
        return obj.items.count()
    get_item_count.short_description = 'Кількість товарів'

    def get_total(self, obj):
        return sum(item.product.price * item.quantity for item in obj.items.all())
    get_total.short_description = 'Загальна сума'

# Адмінка для Order
@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('user', 'total_price', 'status', 'created_at', 'get_item_count')
    list_filter = ('status', 'created_at')
    search_fields = ('user__username', 'total_price')
    date_hierarchy = 'created_at'
    inlines = [OrderItemInline]
    readonly_fields = ('created_at', 'total_price', 'get_item_count')

    def get_item_count(self, obj):
        return obj.items.count()
    get_item_count.short_description = 'Кількість позицій'

# Адмінка для OrderItem
@admin.register(OrderItem)
class OrderItemAdmin(admin.ModelAdmin):
    list_display = ('order', 'product', 'quantity', 'price', 'get_total')
    list_filter = ('order__status', 'order__created_at')
    search_fields = ('product__name', 'order__user__username')
    readonly_fields = ('get_total',)

    def get_total(self, obj):
        return obj.price * obj.quantity
    get_total.short_description = 'Сума'