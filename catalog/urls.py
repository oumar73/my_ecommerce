from django.urls import path
from . import views
app_name = 'catalog'
urlpatterns=[
    path('', views.home, name='home'),
    path('product-detail/<str:slug>/', views.product_detail, name="product_detail"),
    path('all_products_view/', views.all_products_view, name="all_products_view")
]