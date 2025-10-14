from django.urls import path

from recommendation_system.views import recommend, ask_question
from products.views import products

app_name = 'recommendation_system'

urlpatterns = [
    path('', recommend, name='index'),
    path('ask/', ask_question, name='ask'),
    path('subcategory/<int:subcategory_id>/', products, name='subcategory'),
]