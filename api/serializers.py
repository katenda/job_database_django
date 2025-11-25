"""
Django REST Framework serializers for the job database API.
"""
from rest_framework import serializers
from .models import Job, Employer, CV, Application


class EmployerSerializer(serializers.ModelSerializer):
    """Serializer for Employer model."""
    class Meta:
        model = Employer
        fields = '__all__'


class JobSerializer(serializers.ModelSerializer):
    """Serializer for Job model."""
    employer = EmployerSerializer(read_only=True)
    
    class Meta:
        model = Job
        fields = '__all__'


class JobListSerializer(serializers.ModelSerializer):
    """Simplified serializer for job list view."""
    class Meta:
        model = Job
        fields = ['id', 'title', 'company_name', 'location', 'source', 'posted_date', 'job_url', 'created_at']


class CVSerializer(serializers.ModelSerializer):
    """Serializer for CV model."""
    class Meta:
        model = CV
        fields = '__all__'


class ApplicationSerializer(serializers.ModelSerializer):
    """Serializer for Application model."""
    job = JobListSerializer(read_only=True)
    cv = CVSerializer(read_only=True)
    job_id = serializers.IntegerField(write_only=True)
    cv_id = serializers.IntegerField(write_only=True)
    
    class Meta:
        model = Application
        fields = '__all__'
        read_only_fields = ['created_at', 'updated_at']


class ApplicationCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating applications."""
    job_id = serializers.IntegerField(required=True)
    cv_id = serializers.IntegerField(required=True)
    status = serializers.ChoiceField(choices=Application.STATUS_CHOICES, default='draft', required=False)
    application_date = serializers.DateField(required=False, allow_null=True)
    notes = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    follow_up_date = serializers.DateField(required=False, allow_null=True)
    
    class Meta:
        model = Application
        fields = ['job_id', 'cv_id', 'status', 'application_date', 'notes', 'follow_up_date']

