from django.urls import path
from . import views

urlpatterns = [
    path("",                           views.dashboard,         name="dashboard"),
    path("tranzaksiyalar/",            views.transactions,      name="transactions"),
    path("qoshish/",                   views.add_transaction,   name="add_transaction"),
    path("ochirish/<int:pk>/",         views.delete_transaction,name="delete_transaction"),
    path("byudjet/",                   views.budgets,           name="budgets"),
    path("byudjet/<int:cat_id>/",      views.save_budget,       name="save_budget"),
    path("kurs/",                      views.update_rate,       name="update_rate"),
]
