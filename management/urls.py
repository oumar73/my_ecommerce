from django.urls import path
app_name = "management"
from . import views
urlpatterns=[
    path("", views.management, name="management"),
    path("management-product-list/", views.management_product_list, name="management_product_list"),
    path("add-product", views.add_product, name="add_product"),
    path("modify-product/<str:slug>/", views.modify_product, name="modify_product"),
    path('del_product/', views.del_product, name="del_product"),
    path('management-category-list/', views.management_category_list, name="management_category_list"),
    path('del_category/', views.del_category, name="del_category"),
    path('add_category/', views.add_category, name="add_category"),
    path("modify_category/<str:slug>/", views.modify_category, name="modify_category"),
    path('management-orders-list/', views.management_order_list , name="management_order_list"),
    path('management_order_detail/<int:order_id>/', views.management_order_detail , name="management_order_detail"),
    path('management_modifiy_order/<int:order_id>/', views.modify_status_order, name='management_modify_status_order'),
    path('management-sales/', views.management_sales, name='management_sales'),
]