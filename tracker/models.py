from datetime import date
from django.db import models


class Category(models.Model):
    TYPE_CHOICES = [("income", "Daromad"), ("expense", "Xarajat")]

    name   = models.CharField(max_length=100, verbose_name="Nomi")
    type   = models.CharField(max_length=10, choices=TYPE_CHOICES, verbose_name="Turi")
    emoji  = models.CharField(max_length=10, default="💰", verbose_name="Emoji")
    color  = models.CharField(max_length=20, default="#4A6B5A", verbose_name="Rang")

    class Meta:
        ordering = ["type", "name"]
        verbose_name = "Kategoriya"
        verbose_name_plural = "Kategoriyalar"

    def __str__(self):
        return f"{self.emoji} {self.name}"

    def spent_this_month(self, rate=12700):
        """Joriy oyda ushbu kategoriyaga sarflangan summa (UZS ekvivalentida)."""
        today = date.today()
        txns = self.transactions.filter(
            date__year=today.year,
            date__month=today.month,
        )
        total = 0
        for t in txns:
            if t.currency == "UZS":
                total += float(t.amount)
            else:
                total += float(t.amount) * rate
        return total


class Transaction(models.Model):
    CURRENCY_CHOICES = [("UZS", "So'm"), ("USD", "Dollar")]

    category   = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="transactions", verbose_name="Kategoriya"
    )
    amount     = models.DecimalField(max_digits=15, decimal_places=2, verbose_name="Summa")
    currency   = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="UZS", verbose_name="Valyuta")
    date       = models.DateField(verbose_name="Sana")
    note       = models.CharField(max_length=300, blank=True, verbose_name="Izoh")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "Tranzaksiya"
        verbose_name_plural = "Tranzaksiyalar"

    def __str__(self):
        kind = self.category.name if self.category else "Noma'lum"
        return f"{kind} — {self.amount} {self.currency} ({self.date})"

    @property
    def ttype(self):
        """Tranzaksiya turi: income yoki expense."""
        return self.category.type if self.category else "expense"

    def amount_uzs(self, rate=12700):
        """UZS ekvivalentida summa."""
        if self.currency == "UZS":
            return float(self.amount)
        return float(self.amount) * rate


class Budget(models.Model):
    CURRENCY_CHOICES = [("UZS", "So'm"), ("USD", "Dollar")]

    category     = models.OneToOneField(
        Category, on_delete=models.CASCADE,
        related_name="budget",
        limit_choices_to={"type": "expense"},
        verbose_name="Kategoriya"
    )
    limit_amount = models.DecimalField(max_digits=15, decimal_places=2, verbose_name="Limit")
    currency     = models.CharField(max_length=3, choices=CURRENCY_CHOICES, default="UZS", verbose_name="Valyuta")

    class Meta:
        verbose_name = "Byudjet"
        verbose_name_plural = "Byudjetlar"

    def __str__(self):
        return f"{self.category.name}: {self.limit_amount} {self.currency}"

    def limit_uzs(self, rate=12700):
        if self.currency == "UZS":
            return float(self.limit_amount)
        return float(self.limit_amount) * rate


class AppSettings(models.Model):
    """Singleton — ilova sozlamalari."""
    exchange_rate = models.DecimalField(
        max_digits=10, decimal_places=2, default=12700,
        verbose_name="1 USD = ? so'm"
    )

    class Meta:
        verbose_name = "Sozlamalar"
        verbose_name_plural = "Sozlamalar"

    def __str__(self):
        return f"1 USD = {self.exchange_rate} so'm"

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj
