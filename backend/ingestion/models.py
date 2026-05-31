# Create your models here.
from django.db import models
from django.contrib.auth.models import User
import uuid


class Company(models.Model):
    """One row per client company — this is our multi-tenancy anchor"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name_plural = "Companies"


class DataUpload(models.Model):
    """
    Tracks every file upload — who uploaded it, when, what source.
    This is our source-of-truth tracker.
    """
    SOURCE_TYPES = [
        ('SAP', 'SAP Fuel & Procurement'),
        ('UTILITY', 'Utility / Electricity'),
        ('TRAVEL', 'Corporate Travel'),
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='uploads')
    source_type = models.CharField(max_length=20, choices=SOURCE_TYPES)
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    file_name = models.CharField(max_length=255)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    row_count = models.IntegerField(default=0)
    error_count = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.company.name} — {self.source_type} — {self.uploaded_at.date()}"


class EmissionRecord(models.Model):
    """
    The normalized emission row — every source ends up here.
    This is the single source of truth for all emission data.
    """
    SCOPE_CHOICES = [
        (1, 'Scope 1 - Direct'),       # fuel burned on site
        (2, 'Scope 2 - Electricity'),   # purchased electricity
        (3, 'Scope 3 - Travel etc'),    # business travel, supply chain
    ]

    STATUS_CHOICES = [
        ('PENDING', 'Pending Review'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
        ('SUSPICIOUS', 'Flagged as Suspicious'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Where this row came from
    upload = models.ForeignKey(DataUpload, on_delete=models.CASCADE, related_name='records')
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name='records')

    # What it is
    scope = models.IntegerField(choices=SCOPE_CHOICES)
    category = models.CharField(max_length=100)  # e.g. "diesel", "electricity", "flight"
    description = models.TextField(blank=True)

    # When it happened
    activity_date = models.DateField()
    billing_period_start = models.DateField(null=True, blank=True)
    billing_period_end = models.DateField(null=True, blank=True)

    # The actual quantity — always normalized
    quantity = models.DecimalField(max_digits=15, decimal_places=4)
    unit = models.CharField(max_length=50)          # original unit from source
    quantity_normalized = models.DecimalField(      # always in kg or kWh
        max_digits=15, decimal_places=4
    )
    unit_normalized = models.CharField(max_length=50)

    # Raw original data — never lose this
    raw_data = models.JSONField()  # the original row exactly as it came in

    # Review status
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    flag_reason = models.TextField(blank=True)   # why it was flagged suspicious
    reviewed_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='reviewed_records'
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_note = models.TextField(blank=True)

    # Audit trail — was this row ever edited after ingestion?
    was_edited = models.BooleanField(default=False)
    edited_by = models.ForeignKey(
        User, on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='edited_records'
    )
    edited_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.company.name} | Scope {self.scope} | {self.category} | {self.activity_date}"