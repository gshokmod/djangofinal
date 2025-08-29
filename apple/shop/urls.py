from django.urls import path
from .views import CancelOrderView, OrderListView, ProductListView, ProductDetailView, ProfileView, RemoveFromCartView, SearchView, AddReviewView, UserRegisterView, UserLoginView, UserLogoutView, CartView, AddToCartView, OrderCreateView
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path('', ProductListView.as_view(), name='product_list'),
    path('category/<slug:category_slug>/', ProductListView.as_view(), name='product_list_by_category'),
    path('product/<slug:slug>/', ProductDetailView.as_view(), name='product_detail'),
    path('product/<slug:slug>/review/', AddReviewView.as_view(), name='add_review'),
    path('search/', SearchView.as_view(), name='search'),
    path('register/', UserRegisterView.as_view(), name='register'),
    path('login/', UserLoginView.as_view(), name='login'),
    path('logout/', UserLogoutView.as_view(), name='logout'),
    path('cart/', CartView.as_view(), name='cart'),
    path('cart/add/<slug:slug>/', AddToCartView.as_view(), name='add_to_cart'),
    path('order/create/', OrderCreateView.as_view(), name='order_create'),
    path('order/cancel/<int:order_id>/', CancelOrderView.as_view(), name='cancel_order'),
    path('cart/remove/<int:cart_item_id>/', RemoveFromCartView.as_view(), name='remove_from_cart'),
    path('order/list', OrderListView.as_view(), name='order_list_view'),
    path('profile/', ProfileView.as_view(), name='profile'),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)