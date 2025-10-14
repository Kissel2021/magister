from django.contrib import admin
from django import forms
from products.models import Product, ProductCategory, ProductSubCategory, Basket


class ProductAdminForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = '__all__'

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields['subcategory'].queryset = ProductSubCategory.objects.filter(category=self.instance.category)
        elif self.data.get('category'):
            try:
                category_id = int(self.data.get('category'))
                self.fields['subcategory'].queryset = ProductSubCategory.objects.filter(category_id=category_id)
            except (ValueError, TypeError):
                self.fields['subcategory'].queryset = ProductSubCategory.objects.none()
        else:
            self.fields['subcategory'].queryset = ProductSubCategory.objects.none()


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    list_display = ('subcategory', 'name', 'category', 'quantity', 'price')
    fields = ('name', 'description', 'short_description', ('price', 'quantity'), 'image', 'category', 'subcategory')
    readonly_fields = ()
    search_fields = ('name',)
    ordering = ('category',)

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "subcategory":
            selected_category_id = request.POST.get('category', None)
            if selected_category_id:
                kwargs["queryset"] = ProductSubCategory.objects.filter(category_id=selected_category_id)
            else:
                kwargs["queryset"] = ProductSubCategory.objects.none()
        return super().formfield_for_foreignkey(db_field, request, **kwargs)


class BasketAdmin(admin.TabularInline):
    model = Basket
    fields = ('product', 'quantity', 'created_timestamp')
    readonly_fields = ('created_timestamp',)
    extra = 0


admin.site.register(ProductCategory)
admin.site.register(ProductSubCategory)