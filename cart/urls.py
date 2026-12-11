from django.urls import path
from . import views
app_name = 'cart'
urlpatterns = [
    path('', views.cart_view, name='cart'),
    path('add/<slug:product_slug>/', views.add_to_cart, name='add_to_cart'),
    path('item/<slug:product_slug>/increase/', views.increase_cart_item, name='increase_item'),
    path('item/<slug:product_slug>/decrease/', views.decrease_cart_item, name='decrease_item'),
    path('item/<slug:product_slug>/remove/', views.remove_cart_item, name='remove_item'),
]