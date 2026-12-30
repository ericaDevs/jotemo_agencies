from django.db import models
from Properties.models import Property


class Tenant(models.Model):
    STATUS_CHOICES = [
        ('Active', 'Active'),
        ('Pending', 'Pending'),
        ('Vacated', 'Vacated'),
    ]

    full_name = models.CharField(max_length=150)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    property = models.ForeignKey(
        Property,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='tenants',
    )
    unit_number = models.CharField(max_length=50, blank=True)
    rent_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    lease_start = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.full_name


class RentPayment(models.Model):
    STATUS_CHOICES = [
        ('Unpaid', 'Unpaid'),
        ('Partial', 'Partial'),
        ('Paid', 'Paid'),
    ]

    tenant = models.ForeignKey(
        Tenant,
        on_delete=models.CASCADE,
        related_name='payments',
    )
    month = models.DateField(help_text='First day of the billing month (e.g. 2026-12-01)')
    amount_due = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    amount_paid = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Unpaid')
    reference = models.CharField(max_length=100, blank=True, help_text='Optional M-Pesa or bank reference code')
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-month', '-created_at']
        constraints = [
            models.UniqueConstraint(
                fields=['tenant', 'month'],
                name='unique_tenant_payment_month',
            ),
        ]

    def __str__(self):
        return f'{self.tenant.full_name} — {self.month:%b %Y} ({self.status})'
