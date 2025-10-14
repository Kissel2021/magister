from django.urls import path

from products.views import products, product_detail, basket_add, basket_remove

app_name = 'products'

urlpatterns = [
    path('', products, name='index'),
    path('category/<int:category_id>/', products, name='category'),
    path('subcategory/<int:subcategory_id>/', products, name='subcategory'),
    path('product/<int:product_id>/', product_detail, name='product_detail'),
    path('page/<int:page_number>/', products, name='paginator'),
    path('baskets/add/<int:product_id>/', basket_add, name='basket_add'),
    path('baskets/remove/<int:basket_id>/', basket_remove, name='basket_remove'),
]

