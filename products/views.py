from django.shortcuts import render, HttpResponseRedirect, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import ProductCategory, Product, ProductSubCategory, Basket
from django.core.paginator import Paginator
from django.http import JsonResponse


def index(request):
    context = {
        'title': 'Store'
    }
    return render(request, 'products/index.html', context)


def products(request, category_id=None, subcategory_id=None, page_number=1):
    #products = Product.objects.filter(category_id=category_id) if category_id else Product.objects.all()
    if subcategory_id:
        products = Product.objects.filter(subcategory_id=subcategory_id)
    elif category_id:
        products = Product.objects.filter(category_id=category_id)
    else:
        products = Product.objects.all()

    per_page = 3
    paginator = Paginator(products, per_page)
    products_paginator = paginator.page(page_number)

    context = {
        'title': 'Catalog',
        'products': products_paginator,
        'categories': ProductCategory.objects.all(),
        'subcategories': ProductSubCategory.objects.all(),
    }
    return render(request, 'products/products.html', context)


def product_detail(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    context = {
        'title': 'Product Detail',
        'product': product,
    }
    return render(request, 'products/product_detail.html', context)


@login_required
def basket_add(request, product_id):
    product = Product.objects.get(id=product_id)
    baskets = Basket.objects.filter(user=request.user, product=product)

    if not baskets.exists():
        Basket.objects.create(user=request.user, product=product, quantity=1)
    else:
        basket = baskets.first()
        basket.quantity += 1
        basket.save()

    return HttpResponseRedirect(request.META['HTTP_REFERER'])


@login_required
def basket_remove(request, basket_id):
    basket = Basket.objects.get(id=basket_id)
    basket.delete()
    return HttpResponseRedirect(request.META['HTTP_REFERER'])


def checkout(request):
    if request.method == 'POST':
        # Логіка обробки замовлення після підтвердження
        return redirect('order_success')

    user = request.user
    baskets = Basket.objects.filter(user=user)
    context = {
        'user': user,
        'baskets': baskets,
    }
    return render(request, 'checkout.html', context)