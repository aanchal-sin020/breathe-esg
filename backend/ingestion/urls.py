from django.urls import path
from ingestion import views

urlpatterns = [
    path('ingest/sap/', views.ingest_sap, name='ingest-sap'),
    path('ingest/utility/', views.ingest_utility, name='ingest-utility'),
    path('ingest/travel/', views.ingest_travel, name='ingest-travel'),
    path('records/', views.get_records, name='get-records'),
    path('records/<uuid:record_id>/review/', views.review_record, name='review-record'),
    path('uploads/', views.get_uploads, name='get-uploads'),
    path('companies/', views.get_companies, name='get-companies'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
]