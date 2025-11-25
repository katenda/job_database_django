from django.contrib import admin
from .models import Employer, Job, CV, Application


@admin.register(Employer)
class EmployerAdmin(admin.ModelAdmin):
    """Admin interface for Employer model."""
    list_display = ('name', 'industry', 'size', 'headquarters', 'overall_rating', 'review_count', 'created_at')
    list_filter = ('industry', 'size', 'created_at')
    search_fields = ('name', 'industry', 'headquarters', 'description')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'website', 'industry', 'size', 'headquarters', 'description')
        }),
        ('Glassdoor Information', {
            'fields': ('glassdoor_url', 'overall_rating', 'culture_rating', 'compensation_rating', 
                      'work_life_balance_rating', 'review_count')
        }),
        ('Interview Information', {
            'fields': ('interview_tips', 'interview_difficulty', 'interview_experience')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    """Admin interface for Job model."""
    list_display = ('title', 'company_name', 'location', 'source', 'posted_date', 'employment_type', 'created_at')
    list_filter = ('source', 'employment_type', 'posted_date', 'created_at')
    search_fields = ('title', 'company_name', 'location', 'description', 'source')
    readonly_fields = ('created_at', 'updated_at')
    # Removed date_hierarchy due to TEXT field type in existing database
    fieldsets = (
        ('Job Information', {
            'fields': ('title', 'company_name', 'location', 'description', 'job_url', 'source')
        }),
        ('Employment Details', {
            'fields': ('posted_date', 'application_deadline', 'salary_range', 'employment_type', 'employer')
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(CV)
class CVAdmin(admin.ModelAdmin):
    """Admin interface for CV model."""
    list_display = ('title', 'version', 'matching_score', 'created_at', 'updated_at')
    list_filter = ('version', 'created_at', 'updated_at')
    search_fields = ('title', 'content', 'skills', 'education', 'experience')
    readonly_fields = ('created_at', 'updated_at')
    fieldsets = (
        ('CV Information', {
            'fields': ('title', 'version', 'file_path')
        }),
        ('Content', {
            'fields': ('content', 'skills', 'education', 'experience')
        }),
        ('Matching', {
            'fields': ('matching_score',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    """Admin interface for Application model."""
    list_display = ('id', 'job', 'cv', 'status', 'application_date', 'follow_up_date', 'created_at')
    list_filter = ('status', 'application_date', 'follow_up_date', 'created_at')
    search_fields = ('job__title', 'job__company_name', 'cv__title', 'notes', 'status')
    readonly_fields = ('created_at', 'updated_at')
    # Removed date_hierarchy due to TEXT field type in existing database
    fieldsets = (
        ('Application Details', {
            'fields': ('job', 'cv', 'status')
        }),
        ('Dates', {
            'fields': ('application_date', 'follow_up_date')
        }),
        ('Notes', {
            'fields': ('notes',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )
    raw_id_fields = ('job', 'cv')  # Use a widget instead of dropdown for better performance
