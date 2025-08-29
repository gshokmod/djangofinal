from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, CreateView, FormView, TemplateView
from django.contrib.auth.views import LoginView, LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.contrib.postgres.search import SearchQuery
from django.db.models import Q
from django.db import transaction
from django.contrib import messages

from .forms import AddToCartForm, CategoryFilterForm, CustomUserCreationForm, SearchForm, ReviewForm, PhotoForm
from .models import Product, Category, Cart, CartItem, Order, OrderItem, Review, Photo

class ProductListView(ListView):
    model = Product
    template_name = 'shop/product_list.html'
    context_object_name = 'products'
    paginate_by = 10

    def get_queryset(self):
        queryset = super().get_queryset().filter(available=True)
        query = self.request.GET.get('q')
        category_slug = self.request.GET.get('category')
        
        if query:
            queryset = queryset.filter(
                name__icontains=query
            ) | queryset.filter(
                description__icontains=query
            )
        if category_slug:
            queryset = queryset.filter(category__slug=category_slug)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['query'] = self.request.GET.get('q', '')
        context['categories'] = Category.objects.all()
        context['selected_category'] = self.request.GET.get('category', '')
        return context

class ProductDetailView(DetailView):
    model = Product
    template_name = 'shop/product_detail.html'
    context_object_name = 'product'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['reviews'] = self.object.reviews.all()
        context['review_form'] = ReviewForm()
        context['add_to_cart_form'] = AddToCartForm()
        context['photos'] = self.object.photo_set.all()  # Додаткові фото
        context['photo_form'] = PhotoForm()  # Форма для додавання фото
        return context

class SearchView(ListView):
    model = Product
    template_name = 'shop/product_list.html'
    context_object_name = 'products'
    paginate_by = 12

    def get_queryset(self):
        query = self.request.GET.get('q', '')
        if query:
            search_query = SearchQuery(query, config='ukrainian')
            return Product.objects.filter(
                Q(search_index__search=search_query) | Q(name__icontains=query)
            ).order_by('-id')
        return Product.objects.filter(available=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()
        context['search_query'] = self.request.GET.get('q', '')
        return context

class AddReviewView(LoginRequiredMixin, CreateView):
    model = Review
    form_class = ReviewForm
    template_name = 'shop/product_detail.html'

    def form_valid(self, form):
        product = get_object_or_404(Product, slug=self.kwargs['slug'])
        form.instance.user = self.request.user
        form.instance.product = product
        form.save()
        messages.success(self.request, "Відгук успішно додано!")
        return redirect('product_detail', slug=product.slug)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['product'] = get_object_or_404(Product, slug=self.kwargs['slug'])
        context['reviews'] = context['product'].reviews.all()
        return context

class UserRegisterView(CreateView):
    form_class = CustomUserCreationForm
    template_name = 'shop/register.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        messages.success(self.request, "Реєстрація успішна! Увійдіть, будь ласка.")
        return super().form_valid(form)

class UserLoginView(LoginView):
    template_name = 'shop/login.html'
    redirect_authenticated_user = True

    def form_valid(self, form):
        messages.success(self.request, "Ви успішно увійшли!")
        return super().form_valid(form)

class UserLogoutView(LogoutView):
    next_page = reverse_lazy('product_list')

class CartView(LoginRequiredMixin, TemplateView):
    template_name = 'shop/cart.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart = Cart.objects.get_or_create(user=self.request.user)[0]
        context['cart'] = cart
        context['items'] = cart.items.select_related('product')
        context['total_price'] = sum(item.product.price * item.quantity for item in cart.items.all())
        for i, item in enumerate(context['items']):
            item.total = item.product.price * item.quantity
        return context

class AddToCartView(LoginRequiredMixin, FormView):
    template_name = 'shop/add_to_cart.html'
    form_class = AddToCartForm
    success_url = reverse_lazy('cart')

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['initial'] = {'quantity': 1}
        return kwargs

    def form_valid(self, form):
        product = get_object_or_404(Product, slug=self.kwargs['slug'])
        cart, created = Cart.objects.get_or_create(user=self.request.user)
        quantity = form.cleaned_data['quantity']
        cart_item, item_created = CartItem.objects.get_or_create(
            cart=cart,
            product=product,
            defaults={'quantity': quantity}
        )
        if not item_created:
            cart_item.quantity += quantity
        else:
            cart_item.quantity = quantity
        cart_item.save()
        messages.success(self.request, f"{product.name} додано до кошика!")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['product'] = get_object_or_404(Product, slug=self.kwargs['slug'])
        return context

    def get(self, request, *args, **kwargs):
        return redirect('product_detail', slug=self.kwargs['slug'])

class RemoveFromCartView(LoginRequiredMixin, TemplateView):
    template_name = 'shop/remove_from_cart.html'

    def get(self, request, *args, **kwargs):
        cart_item_id = self.kwargs['cart_item_id']
        cart_item = get_object_or_404(CartItem, id=cart_item_id, cart__user=request.user)
        product_name = cart_item.product.name
        cart_item.delete()
        messages.success(request, f"Товар {product_name} видалено з кошика.")
        return redirect('cart')

class OrderCreateView(LoginRequiredMixin, CreateView):
    model = Order
    fields = []
    template_name = 'shop/order_create.html'
    success_url = reverse_lazy('product_list')

    def form_valid(self, form):
        cart = get_object_or_404(Cart, user=self.request.user)
        if not cart.items.exists():
            messages.error(self.request, "Кошик порожній!")
            return redirect('cart')
        
        with transaction.atomic():
            order = form.save(commit=False)
            order.user = self.request.user
            order.total_price = sum(item.product.price * item.quantity for item in cart.items.all())
            order.save()
            
            for item in cart.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.price
                )
            
            cart.items.all().delete()
        messages.success(self.request, "Замовлення успішно створено!")
        return super().form_valid(form)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cart = Cart.objects.get(user=self.request.user)
        context['cart_items'] = cart.items.select_related('product')
        context['total_price'] = sum(item.product.price * item.quantity for item in cart.items.all())
        for i, item in enumerate(context['cart_items']):
            item.total = item.product.price * item.quantity
        return context

class OrderListView(LoginRequiredMixin, TemplateView):
    template_name = 'shop/order_list.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['orders'] = Order.objects.filter(user=self.request.user).prefetch_related('items__product').order_by('-created_at')
        return context

class CancelOrderView(LoginRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        order_id = self.kwargs['order_id']
        order = get_object_or_404(Order, id=order_id, user=request.user)
        if order.status != 'cancelled':
            order.status = 'cancelled'
            order.save()
            messages.success(request, f"Замовлення #{order.id} успішно скасовано.")
        else:
            messages.info(request, f"Замовлення #{order.id} вже скасовано.")
        return redirect('order_list')

class AddPhotoView(LoginRequiredMixin, CreateView):
    model = Photo
    form_class = PhotoForm
    template_name = 'shop/product_detail.html'

    def form_valid(self, form):
        product = get_object_or_404(Product, slug=self.kwargs['slug'])
        form.instance.product = product
        form.save()
        messages.success(self.request, "Фото успішно додано!")
        return redirect('product_detail', slug=product.slug)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        product = get_object_or_404(Product, slug=self.kwargs['slug'])
        context['product'] = product
        context['photos'] = product.photo_set.all()
        context['reviews'] = product.reviews.all()
        context['review_form'] = ReviewForm()
        context['add_to_cart_form'] = AddToCartForm()
        return context
    
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import ListView
from .models import Order

class ProfileView(LoginRequiredMixin, ListView):
    model = Order
    template_name = 'shop/order_list.html'  
    context_object_name = 'orders'

    def get_queryset(self):
        queryset = Order.objects.filter(user=self.request.user).order_by('-created_at')
        print(f"Orders for user {self.request.user.username}: {queryset}")  
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        print(f"Context orders: {context['orders']}")  # Дебаг