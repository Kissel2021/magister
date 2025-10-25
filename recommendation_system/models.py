from django.db import models
from products.models import ProductCategory, ProductSubCategory


class Tool(models.Model):
    name = models.CharField(max_length=255, verbose_name="Название инструмента")
    marking = models.CharField(max_length=50, verbose_name="Маркировка")

    description = models.TextField(blank=True, null=True, verbose_name="Описание")
    subcategory = models.ForeignKey(
        ProductSubCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Подкатегория"
    )

    class Meta:
        verbose_name = "Инструмент"
        verbose_name_plural = "Инструменты"

    def __str__(self):
        return f"{self.name} ({self.marking})"


class Material(models.Model):
    primary_name = models.CharField(max_length=255, verbose_name="Название материала")
    synonyms = models.TextField(blank=True, null=True, verbose_name="Синонимы")

    material_group = models.CharField(
        max_length=100,
        blank=True,
        null=True,
        verbose_name="Группа материалов"  # Напр.: 'Метали', 'Крупи', 'Сплави', 'Деревина'
    )

    class Meta:
        verbose_name = "Материал"
        verbose_name_plural = "Материали"

    def __str__(self):
        return self.primary_name


class Recommendation(models.Model):
    tool = models.ForeignKey(
        Tool,
        on_delete=models.CASCADE,
        related_name="recommendations",
        verbose_name="Инструмент"
    )
    material = models.ForeignKey(
        Material,
        on_delete=models.CASCADE,
        related_name="recommendations",
        verbose_name="Материал"
    )
    description = models.TextField(blank=True, null=True, verbose_name="Примечание")

    class Meta:
        verbose_name = "Рекомендация"
        verbose_name_plural = "Рекомендации"
        # Забезпечуємо унікальність пари інструмент-матеріал
        unique_together = ('tool', 'material')

    def __str__(self):
        return f"{self.tool} → {self.material}"


