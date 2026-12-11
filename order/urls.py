from django.urls import path
from . import views

app_name = 'order'

urlpatterns = [
    path('', views.order_view, name='order'),
    path('confirmation/<int:order_id>/', views.order_confirmation, name='order_confirmation'),
    path('history/', views.orders_history, name='orders_history'),
    path('detail/<int:order_id>/', views.order_detail, name='order_detail'),
    path('modify_status_order/<int:id>/', views.modify_status_order, name='modify_status_order')
]