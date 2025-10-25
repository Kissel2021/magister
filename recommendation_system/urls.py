from django.urls import path

from recommendation_system.views import recommend, ask, assistant
from products.views import products

app_name = 'recommendation_system'

urlpatterns = [
    path('', recommend, name='index'),
    path('ask/', ask, name='ask'),
    path("assistant/", assistant, name="assistant"),
    path('subcategory/<int:subcategory_id>/', products, name='subcategory'),
]