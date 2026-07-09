from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.http import require_POST
from django.db.models import Q

from .models import Category, Transaction, Budget, AppSettings

MONTHS_UZ = [
    "", "Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
    "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr",
]

# ─── Boshlang'ich kategoriyalar ──────────────────────────────────
DEFAULT_CATEGORIES = [
    # Xarajatlar
    ("Oziq-ovqat",    "expense", "🛒", "#A23E2B"),
    ("Transport",     "expense", "🚗", "#B5663C"),
    ("Kommunal",      "expense", "🏠", "#946B2D"),
    ("Kiyim-kechak",  "expense", "👔", "#8A6A4C"),
    ("Sog'liq",       "expense", "❤️", "#8B3A3A"),
    ("Ta'lim",        "expense", "🎓", "#5C5189"),
    ("O'yin-kulgi",   "expense", "😊", "#A3793C"),
    ("Aloqa",         "expense", "📱", "#4A6B5A"),
    ("Boshqa xarajat","expense", "📦", "#6B6258"),
    # Daromadlar
    ("Maosh",         "income",  "💵", "#1F6B4D"),
    ("Loyiha daromad","income",  "📈", "#2D7A5F"),
    ("Sovg'a",        "income",  "🎁", "#3D8B6D"),
    ("Boshqa daromad","income",  "➕", "#4F9C7D"),
]


def seed_categories():
    """Kategoriyalar mavjud bo'lmasa, standartlarni yaratadi."""
    if not Category.objects.exists():
        Category.objects.bulk_create([
            Category(name=n, type=t, emoji=e, color=c)
            for n, t, e, c in DEFAULT_CATEGORIES
        ])


def fmt_uzs(amount):
    """Sonni '1 234 567 so'm' formatga o'tkazadi."""
    try:
        n = int(round(float(amount)))
        sign = "-" if n < 0 else ""
        return sign + "{:,}".format(abs(n)).replace(",", " ") + " so'm"
    except Exception:
        return "0 so'm"


def fmt_usd(amount):
    try:
        v = float(amount)
        sign = "-" if v < 0 else ""
        return sign + "$" + "{:,.2f}".format(abs(v))
    except Exception:
        return "$0.00"


# ─── Dashboard ───────────────────────────────────────────────────
def dashboard(request):
    seed_categories()
    settings = AppSettings.get()
    rate = float(settings.exchange_rate)

    transactions = Transaction.objects.select_related("category").all()

    income_eq = 0.0
    expense_eq = 0.0
    for t in transactions:
        uzs = t.amount_uzs(rate)
        if t.ttype == "income":
            income_eq += uzs
        else:
            expense_eq += uzs

    balance_eq = income_eq - expense_eq

    recent = transactions[:15]

    expense_cats = Category.objects.filter(type="expense")
    income_cats  = Category.objects.filter(type="income")

    # Joriy oy statistikasi
    today = date.today()
    month_txns = transactions.filter(date__year=today.year, date__month=today.month)
    month_income  = sum(t.amount_uzs(rate) for t in month_txns if t.ttype == "income")
    month_expense = sum(t.amount_uzs(rate) for t in month_txns if t.ttype == "expense")

    context = {
        "income_uzs":    fmt_uzs(income_eq),
        "income_usd":    fmt_usd(income_eq / rate) if rate else "$0",
        "expense_uzs":   fmt_uzs(expense_eq),
        "expense_usd":   fmt_usd(expense_eq / rate) if rate else "$0",
        "balance_uzs":   fmt_uzs(balance_eq),
        "balance_usd":   fmt_usd(balance_eq / rate) if rate else "$0",
        "balance_neg":   balance_eq < 0,
        "month_income":  fmt_uzs(month_income),
        "month_expense": fmt_uzs(month_expense),
        "month_name":    MONTHS_UZ[today.month],
        "recent":        recent,
        "expense_cats":  expense_cats,
        "income_cats":   income_cats,
        "settings":      settings,
        "today":         today,
    }
    return render(request, "tracker/dashboard.html", context)


# ─── Barcha tranzaksiyalar ────────────────────────────────────────
def transactions(request):
    seed_categories()
    settings = AppSettings.get()
    rate = float(settings.exchange_rate)

    ttype    = request.GET.get("type", "all")
    cat_id   = request.GET.get("cat", "")
    currency = request.GET.get("cur", "")

    qs = Transaction.objects.select_related("category").all()
    if ttype in ("income", "expense"):
        qs = qs.filter(category__type=ttype)
    if cat_id.isdigit():
        qs = qs.filter(category_id=int(cat_id))
    if currency in ("UZS", "USD"):
        qs = qs.filter(currency=currency)

    # Jami hisob
    income_eq  = sum(t.amount_uzs(rate) for t in qs if t.ttype == "income")
    expense_eq = sum(t.amount_uzs(rate) for t in qs if t.ttype == "expense")

    expense_cats = Category.objects.filter(type="expense")
    income_cats  = Category.objects.filter(type="income")
    all_cats     = list(expense_cats) + list(income_cats)

    context = {
        "transactions":  qs,
        "all_cats":      all_cats,
        "expense_cats":  expense_cats,
        "income_cats":   income_cats,
        "settings":      settings,
        "income_eq":     fmt_uzs(income_eq),
        "expense_eq":    fmt_uzs(expense_eq),
        "ttype":         ttype,
        "cat_id":        cat_id,
        "currency":      currency,
        "today":         date.today(),
    }
    return render(request, "tracker/transactions.html", context)


# ─── Tranzaksiya qo'shish ─────────────────────────────────────────
@require_POST
def add_transaction(request):
    cat_id   = request.POST.get("category")
    amount   = request.POST.get("amount", "").replace(" ", "").replace(",", ".")
    currency = request.POST.get("currency", "UZS")
    day      = request.POST.get("date", str(date.today()))
    note     = request.POST.get("note", "").strip()

    try:
        cat = Category.objects.get(pk=int(cat_id))
        amt = float(amount)
        if amt <= 0:
            raise ValueError("Summa musbat bo'lishi kerak")
        t_date = date.fromisoformat(day)
        Transaction.objects.create(
            category=cat, amount=amt,
            currency=currency, date=t_date, note=note,
        )
    except Exception:
        pass

    return redirect("dashboard")


# ─── Tranzaksiya o'chirish ────────────────────────────────────────
@require_POST
def delete_transaction(request, pk):
    get_object_or_404(Transaction, pk=pk).delete()
    next_url = request.POST.get("next", "dashboard")
    if next_url == "transactions":
        return redirect("transactions")
    return redirect("dashboard")


# ─── Byudjet sahifasi ─────────────────────────────────────────────
def budgets(request):
    seed_categories()
    settings = AppSettings.get()
    rate = float(settings.exchange_rate)
    today = date.today()

    expense_cats = Category.objects.filter(type="expense").prefetch_related("budget")
    budget_data = []
    for cat in expense_cats:
        spent = cat.spent_this_month(rate)
        try:
            b = cat.budget
            limit = b.limit_uzs(rate)
            pct   = min(100, round(spent / limit * 100)) if limit > 0 else 0
            over  = spent > limit and limit > 0
        except Budget.DoesNotExist:
            b, limit, pct, over = None, 0, 0, False

        budget_data.append({
            "cat":    cat,
            "budget": b,
            "spent":  fmt_uzs(spent),
            "limit":  fmt_uzs(limit) if limit else "—",
            "pct":    pct,
            "over":   over,
        })

    context = {
        "budget_data": budget_data,
        "settings":    settings,
        "month_name":  MONTHS_UZ[today.month],
    }
    return render(request, "tracker/budgets.html", context)


# ─── Byudjet saqlash ─────────────────────────────────────────────
@require_POST
def save_budget(request, cat_id):
    cat      = get_object_or_404(Category, pk=cat_id, type="expense")
    limit    = request.POST.get("limit", "").replace(" ", "").replace(",", ".")
    currency = request.POST.get("currency", "UZS")

    try:
        limit_val = float(limit)
        if limit_val > 0:
            Budget.objects.update_or_create(
                category=cat,
                defaults={"limit_amount": limit_val, "currency": currency},
            )
        else:
            Budget.objects.filter(category=cat).delete()
    except ValueError:
        pass

    return redirect("budgets")


# ─── Kurs yangilash ──────────────────────────────────────────────
@require_POST
def update_rate(request):
    rate_str = request.POST.get("rate", "").replace(" ", "").replace(",", ".")
    try:
        rate = float(rate_str)
        if rate > 0:
            s = AppSettings.get()
            s.exchange_rate = rate
            s.save()
    except ValueError:
        pass
    return redirect("dashboard")
