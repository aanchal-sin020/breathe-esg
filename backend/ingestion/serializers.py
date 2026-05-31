from rest_framework import serializers
from .models import Company, DataUpload, EmissionRecord


class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = '__all__'


class DataUploadSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    uploaded_by_name = serializers.CharField(source='uploaded_by.username', read_only=True)

    class Meta:
        model = DataUpload
        fields = '__all__'


class EmissionRecordSerializer(serializers.ModelSerializer):
    company_name = serializers.CharField(source='company.name', read_only=True)
    reviewed_by_name = serializers.CharField(source='reviewed_by.username', read_only=True)
    upload_source = serializers.CharField(source='upload.source_type', read_only=True)

    class Meta:
        model = EmissionRecord
        fields = '__all__'