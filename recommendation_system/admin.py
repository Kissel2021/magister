from django.contrib import admin
from .models import Recommendation, Tool, Material


# =================================================================
# ІНЛАЙН-РЕДАКТОР для Recommendation
# Дозволяє редагувати зв'язки (Recommendation) прямо на сторінці Tool.
# =================================================================

class RecommendationInline(admin.TabularInline):
    # Використовуємо TabularInline для компактного відображення
    model = Recommendation
    extra = 1  # Дозволяє додавати один новий рядок за замовчуванням
    # Показуємо тільки матеріал та опис, tool вже задано контекстом
    fields = ['material', 'description']
    autocomplete_fields = ['material']  # Додаємо пошук для Material


# =================================================================
# 1. Реєстрація Tool
# =================================================================

@admin.register(Tool)
class ToolAdmin(admin.ModelAdmin):
    list_display = ("marking", "name", "subcategory")
    search_fields = ("marking", "name", "description")
    list_filter = ("subcategory",)

    # Додаємо інлайн-редактор, щоб бачити всі матеріали,
    # для яких підходить цей інструмент.
    inlines = [RecommendationInline]

    fieldsets = (
        ("Основна інформація про інструмент", {
            "fields": ("name", "marking", "description", "subcategory"),
        }),
    )


# =================================================================
# 2. Реєстрація Material
# =================================================================

@admin.register(Material)
class MaterialAdmin(admin.ModelAdmin):
    list_display = ("primary_name", "material_group")
    search_fields = ("primary_name", "synonyms", "material_group")
    list_filter = ("material_group",)

    # Допомагає швидко знайти матеріал при редагуванні Recommendation
    # за зовнішнім ключем.
    # Це необхідно для коректної роботи autocomplete_fields у RecommendationInline

    fieldsets = (
        ("Матеріал та синоніми", {
            "fields": ("primary_name", "synonyms", "material_group"),
            "description": "Синоніми критично важливі для пошуку AI-агентом.",
        }),
    )


# =================================================================
# 3. Реєстрація Recommendation
# =================================================================

@admin.register(Recommendation)
class RecommendationAdmin(admin.ModelAdmin):
    list_display = ("material", "tool", "description")
    search_fields = ("material__primary_name", "tool__name", "tool__marking")
    list_filter = ("tool", "material")

    # Для зв'язуючої таблиці краще використовувати автозаповнення,
    # оскільки об'єктів може бути багато.
    autocomplete_fields = ["material", "tool"]