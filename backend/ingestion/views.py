import csv
import io
from datetime import datetime
from decimal import Decimal
from django.contrib.auth import authenticate, login, logout
from django.utils import timezone
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response

from .models import Company, DataUpload, EmissionRecord
from .serializers import EmissionRecordSerializer, DataUploadSerializer


UNIT_CONVERSIONS = {
    'L': ('kg', Decimal('0.832')),
    'M3': ('kg', Decimal('0.717')),
    'KG': ('kg', Decimal('1.0')),
    'KWH': ('kWh', Decimal('1.0')),
    'MWH': ('kWh', Decimal('1000.0')),
}

AIRPORT_COORDS = {
    'LHR': (51.4775, -0.4614),
    'JFK': (40.6413, -73.7781),
    'BOM': (19.0896, 72.8656),
    'DXB': (25.2532, 55.3657),
    'SIN': (1.3644, 103.9915),
    'SYD': (-33.9399, 151.1753),
    'DEL': (28.5562, 77.1000),
    'LAX': (33.9425, -118.4081),
}


def calculate_flight_distance(origin, destination):
    import math
    if origin not in AIRPORT_COORDS or destination not in AIRPORT_COORDS:
        return Decimal('0')
    lat1, lon1 = AIRPORT_COORDS[origin]
    lat2, lon2 = AIRPORT_COORDS[destination]
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * \
        math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    return Decimal(str(round(R * c, 2)))


def flag_suspicious(quantity, category):
    thresholds = {
        'diesel': 10000,
        'petrol': 10000,
        'natural_gas': 50000,
        'electricity': 500000,
        'flight': 20000,
    }
    threshold = thresholds.get(category.lower(), 99999999)
    return quantity > Decimal(str(threshold))


@api_view(['POST'])
@permission_classes([AllowAny])
def ingest_sap(request):
    if 'file' not in request.FILES:
        return Response({'error': 'No file provided'}, status=400)
    company_id = request.data.get('company_id')
    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response({'error': 'Company not found'}, status=404)
    file = request.FILES['file']
    upload = DataUpload.objects.create(
        company=company,
        source_type='SAP',
        uploaded_by=request.user if request.user.is_authenticated else None,
        file_name=file.name,
    )
    records_created = 0
    errors = 0
    decoded = file.read().decode('utf-8')
    reader = csv.DictReader(io.StringIO(decoded))
    for row in reader:
        try:
            raw_date = row.get('BLDAT', '')
            activity_date = datetime.strptime(raw_date, '%Y%m%d').date()
            quantity = Decimal(str(row.get('MENGE', '0')))
            unit = row.get('MEINS', 'KG').upper()
            description = row.get('TXZ01', '')
            material = row.get('MATNR', '').upper()
            if 'DIESEL' in material:
                category = 'diesel'
            elif 'PETROL' in material or 'BENZIN' in description.upper():
                category = 'petrol'
            elif 'NGAS' in material or 'ERDGAS' in description.upper():
                category = 'natural_gas'
            else:
                category = 'other_fuel'
            conv_unit, conv_factor = UNIT_CONVERSIONS.get(unit, ('kg', Decimal('1.0')))
            quantity_normalized = quantity * conv_factor
            is_suspicious = flag_suspicious(quantity_normalized, category)
            EmissionRecord.objects.create(
                upload=upload,
                company=company,
                scope=1,
                category=category,
                description=description,
                activity_date=activity_date,
                quantity=quantity,
                unit=unit,
                quantity_normalized=quantity_normalized,
                unit_normalized=conv_unit,
                raw_data=dict(row),
                status='SUSPICIOUS' if is_suspicious else 'PENDING',
                flag_reason='Quantity exceeds expected threshold' if is_suspicious else '',
            )
            records_created += 1
        except Exception as e:
            errors += 1
            continue
    upload.row_count = records_created
    upload.error_count = errors
    upload.save()
    return Response({
        'message': 'SAP ingestion complete',
        'records_created': records_created,
        'errors': errors,
        'upload_id': str(upload.id)
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def ingest_utility(request):
    if 'file' not in request.FILES:
        return Response({'error': 'No file provided'}, status=400)
    company_id = request.data.get('company_id')
    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response({'error': 'Company not found'}, status=404)
    file = request.FILES['file']
    upload = DataUpload.objects.create(
        company=company,
        source_type='UTILITY',
        uploaded_by=request.user if request.user.is_authenticated else None,
        file_name=file.name,
    )
    records_created = 0
    errors = 0
    decoded = file.read().decode('utf-8')
    reader = csv.DictReader(io.StringIO(decoded))
    for row in reader:
        try:
            period_start = datetime.strptime(row['billing_period_start'], '%Y-%m-%d').date()
            period_end = datetime.strptime(row['billing_period_end'], '%Y-%m-%d').date()
            quantity = Decimal(str(row.get('consumption_kwh', '0')))
            is_suspicious = flag_suspicious(quantity, 'electricity')
            EmissionRecord.objects.create(
                upload=upload,
                company=company,
                scope=2,
                category='electricity',
                description=f"{row.get('site_name', '')} — {row.get('meter_id', '')}",
                activity_date=period_start,
                billing_period_start=period_start,
                billing_period_end=period_end,
                quantity=quantity,
                unit='kWh',
                quantity_normalized=quantity,
                unit_normalized='kWh',
                raw_data=dict(row),
                status='SUSPICIOUS' if is_suspicious else 'PENDING',
                flag_reason='Quantity exceeds expected threshold' if is_suspicious else '',
            )
            records_created += 1
        except Exception as e:
            errors += 1
            continue
    upload.row_count = records_created
    upload.error_count = errors
    upload.save()
    return Response({
        'message': 'Utility ingestion complete',
        'records_created': records_created,
        'errors': errors,
        'upload_id': str(upload.id)
    })


@api_view(['POST'])
@permission_classes([AllowAny])
def ingest_travel(request):
    if 'file' not in request.FILES:
        return Response({'error': 'No file provided'}, status=400)
    company_id = request.data.get('company_id')
    try:
        company = Company.objects.get(id=company_id)
    except Company.DoesNotExist:
        return Response({'error': 'Company not found'}, status=404)
    file = request.FILES['file']
    upload = DataUpload.objects.create(
        company=company,
        source_type='TRAVEL',
        uploaded_by=request.user if request.user.is_authenticated else None,
        file_name=file.name,
    )
    records_created = 0
    errors = 0
    decoded = file.read().decode('utf-8')
    reader = csv.DictReader(io.StringIO(decoded))
    for row in reader:
        try:
            activity_date = datetime.strptime(row['travel_date'], '%Y-%m-%d').date()
            travel_type = row.get('travel_type', '').lower()
            if travel_type == 'flight':
                origin = row.get('origin', '')
                destination = row.get('destination', '')
                distance = calculate_flight_distance(origin, destination)
                category = 'flight'
            elif travel_type == 'hotel':
                distance = Decimal(str(row.get('nights', '1')))
                category = 'hotel'
            else:
                distance = Decimal(str(row.get('distance_km', '0') or '0'))
                category = 'ground_transport'
            EmissionRecord.objects.create(
                upload=upload,
                company=company,
                scope=3,
                category=category,
                description=f"{travel_type} — {row.get('origin', '')} to {row.get('destination', '')}",
                activity_date=activity_date,
                quantity=distance,
                unit='km' if travel_type != 'hotel' else 'nights',
                quantity_normalized=distance,
                unit_normalized='km' if travel_type != 'hotel' else 'nights',
                raw_data=dict(row),
                status='PENDING',
            )
            records_created += 1
        except Exception as e:
            errors += 1
            continue
    upload.row_count = records_created
    upload.error_count = errors
    upload.save()
    return Response({
        'message': 'Travel ingestion complete',
        'records_created': records_created,
        'errors': errors,
        'upload_id': str(upload.id)
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def get_records(request):
    company_id = request.query_params.get('company_id')
    status_filter = request.query_params.get('status')
    source_filter = request.query_params.get('source')
    records = EmissionRecord.objects.select_related('company', 'upload', 'reviewed_by')
    if company_id:
        records = records.filter(company_id=company_id)
    if status_filter:
        records = records.filter(status=status_filter)
    if source_filter:
        records = records.filter(upload__source_type=source_filter)
    records = records.order_by('-created_at')
    serializer = EmissionRecordSerializer(records, many=True)
    return Response(serializer.data)


@api_view(['PATCH'])
@permission_classes([AllowAny])
def review_record(request, record_id):
    try:
        record = EmissionRecord.objects.get(id=record_id)
    except EmissionRecord.DoesNotExist:
        return Response({'error': 'Record not found'}, status=404)
    new_status = request.data.get('status')
    if new_status not in ['APPROVED', 'REJECTED']:
        return Response({'error': 'Status must be APPROVED or REJECTED'}, status=400)
    record.status = new_status
    record.reviewed_by = request.user
    record.reviewed_at = timezone.now()
    record.review_note = request.data.get('review_note', '')
    record.save()
    return Response({'message': f'Record {new_status.lower()} successfully'})


@api_view(['GET'])
@permission_classes([AllowAny])
def get_uploads(request):
    company_id = request.query_params.get('company_id')
    uploads = DataUpload.objects.select_related('company', 'uploaded_by')
    if company_id:
        uploads = uploads.filter(company_id=company_id)
    uploads = uploads.order_by('-uploaded_at')
    serializer = DataUploadSerializer(uploads, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_companies(request):
    from .serializers import CompanySerializer
    companies = Company.objects.all()
    serializer = CompanySerializer(companies, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    username = request.data.get('username')
    password = request.data.get('password')
    user = authenticate(request, username=username, password=password)
    if user:
        login(request, user)
        return Response({
            'message': 'Login successful',
            'username': user.username,
        })
    return Response({'error': 'Invalid credentials'}, status=400)


@api_view(['POST'])
@permission_classes([AllowAny])
def logout_view(request):
    logout(request)
    return Response({'message': 'Logged out'})