from django.contrib import admin
from .models import Company, DataUpload, EmissionRecord

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ['name', 'created_at']

@admin.register(DataUpload)
class DataUploadAdmin(admin.ModelAdmin):
    list_display = ['company', 'source_type', 'uploaded_by', 'uploaded_at', 'status', 'row_count']

@admin.register(EmissionRecord)
class EmissionRecordAdmin(admin.ModelAdmin):
    list_display = ['company', 'scope', 'category', 'quantity', 'unit', 'status', 'activity_date']
    list_filter = ['scope', 'status', 'category']
