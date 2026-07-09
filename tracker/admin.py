from django.contrib import admin
from .models import Category, Transaction, Budget, AppSettings


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display  = ("emoji", "name", "type", "color")
    list_filter   = ("type",)


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display  = ("category", "amount", "currency", "date", "note")
    list_filter   = ("category__type", "currency", "date")
    date_hierarchy = "date"
    search_fields = ("note", "category__name")


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ("category", "limit_amount", "currency")


@admin.register(AppSettings)
class AppSettingsAdmin(admin.ModelAdmin):
    list_display = ("exchange_rate",)
