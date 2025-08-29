from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
import os
import requests
from django.db import models
from django.contrib.postgres.fields import JSONField
from django.utils.text import slugify
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True, verbose_name="Назва категорії")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="URL-слаг")
    description = models.TextField(blank=True, null=True, verbose_name="Опис")

    class Meta:
        verbose_name = "Категорія"
        verbose_name_plural = "Категорії"

    def __str__(self):
        return self.name



class Product(models.Model):
    category = models.ForeignKey(Category, related_name='products', on_delete=models.CASCADE, verbose_name="Категорія")
    name = models.CharField(max_length=200, verbose_name="Назва продукту")
    slug = models.SlugField(max_length=200, unique=True, verbose_name="URL-слаг")
    description = models.TextField(verbose_name="Опис")
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], verbose_name="Ціна")
    stock = models.PositiveIntegerField(verbose_name="Кількість на складі")
    available = models.BooleanField(default=True, verbose_name="Доступний")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата оновлення")
    image = models.ImageField(upload_to='products/preview/', blank=True, null=True, verbose_name="Зображення")
    image_url = models.URLField(max_length=200, blank=True, null=True, verbose_name="URL зображення")
    search_index = models.TextField(blank=True, null=True, verbose_name="Пошуковий індекс")

    class Meta:
        verbose_name = "Продукт"
        verbose_name_plural = "Продукти"
        indexes = [
            models.Index(fields=['name', 'description']),
        ]

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if self.image_url and not self.image:
            try:
                response = requests.get(self.image_url, stream=True)
                response.raise_for_status()
                file_name = os.path.basename(self.image_url)
                if not file_name or '.' not in file_name:
                    file_name = f"product_image_{self.slug or self.name}.jpg"
                file_content = ContentFile(response.content)
                file_path = default_storage.save(f'products/{self.created_at.strftime("%Y/%m/%d/")}{file_name}', file_content)
                self.image = file_path
            except requests.RequestException as e:
                print(f"Помилка завантаження зображення: {e}")
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

class Photo(models.Model):
    photo = models.ImageField(upload_to='products/photo/', blank=True, null=True, verbose_name="Зображення")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    
    class Meta:
        verbose_name = "Фото товару"
        verbose_name_plural = "Фото товару"

    def save(self, *args, **kwargs):
        if self.photo:
            try:
                response = requests.get(self.photo, stream=True)
                response.raise_for_status()
                file_name = os.path.basename(self.photo)
                if not file_name or '.' not in file_name:
                    file_name = f"product_photo_{self.photo}.jpg"
                file_content = ContentFile(response.content)
                file_path = default_storage.save(f'products/{self.created_at.strftime("%Y/%m/%d/")}{file_name}', file_content)
                self.image = file_path
            except requests.RequestException as e:
                print(f"Помилка завантаження зображення: {e}")
        super().save(*args, **kwargs)

class Cart(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name="Користувач")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата оновлення")

    class Meta:
        verbose_name = "Кошик"
        verbose_name_plural = "Кошики"

    def __str__(self):
        return f"Кошик {self.user.username}"

class CartItem(models.Model):
    cart = models.ForeignKey(Cart, related_name='items', on_delete=models.CASCADE, verbose_name="Кошик")
    product = models.ForeignKey(Product, related_name='cart_items', on_delete=models.CASCADE, verbose_name="Продукт")
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)], verbose_name="Кількість")

    class Meta:
        verbose_name = "Елемент кошика"
        verbose_name_plural = "Елементи кошика"
        unique_together = ['cart', 'product']

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

class Order(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Очікує'),
        ('completed', 'Виконано'),
        ('cancelled', 'Скасовано'),
    )
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name="Користувач")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Загальна сума")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Дата оновлення")
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Статус")

    class Meta:
        verbose_name = "Замовлення"
        verbose_name_plural = "Замовлення"

    def __str__(self):
        return f"Замовлення #{self.id} ({self.user.username})"

class OrderItem(models.Model):
    order = models.ForeignKey(Order, related_name='items', on_delete=models.CASCADE, verbose_name="Замовлення")
    product = models.ForeignKey(Product, related_name='order_items', on_delete=models.CASCADE, verbose_name="Продукт")
    quantity = models.PositiveIntegerField(validators=[MinValueValidator(1)], verbose_name="Кількість")
    price = models.DecimalField(max_digits=10, decimal_places=2, validators=[MinValueValidator(0)], verbose_name="Ціна за одиницю")

    class Meta:
        verbose_name = "Елемент замовлення"
        verbose_name_plural = "Елементи замовлення"

    def __str__(self):
        return f"{self.quantity} x {self.product.name}"

class Review(models.Model):
    product = models.ForeignKey(Product, related_name='reviews', on_delete=models.CASCADE, verbose_name="Продукт")
    user = models.ForeignKey(User, related_name='reviews', on_delete=models.CASCADE, verbose_name="Користувач")
    rating = models.PositiveIntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Оцінка")
    comment = models.TextField(blank=True, null=True, verbose_name="Коментар")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата створення")

    class Meta:
        verbose_name = "Відгук"
        verbose_name_plural = "Відгуки"
        unique_together = ['product', 'user']

    def __str__(self):
        return f"Відгук від {self.user.username} на {self.product.name}"
    

