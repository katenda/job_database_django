"""
Django models that map to existing database tables.
Using managed=False to work with existing SQLite database.
"""
from django.db import models


class Employer(models.Model):
    """Employer/Company model."""
    name = models.CharField(max_length=255, unique=True)
    website = models.URLField(null=True, blank=True)
    industry = models.CharField(max_length=255, null=True, blank=True)
    size = models.CharField(max_length=100, null=True, blank=True)
    headquarters = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    glassdoor_url = models.URLField(null=True, blank=True)
    overall_rating = models.FloatField(null=True, blank=True)
    culture_rating = models.FloatField(null=True, blank=True)
    compensation_rating = models.FloatField(null=True, blank=True)
    work_life_balance_rating = models.FloatField(null=True, blank=True)
    review_count = models.IntegerField(default=0)
    interview_tips = models.TextField(null=True, blank=True)
    interview_difficulty = models.CharField(max_length=100, null=True, blank=True)
    interview_experience = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'employers'
        managed = False  # Use existing table
    
    def __str__(self):
        return self.name


class Job(models.Model):
    """Job posting model."""
    title = models.CharField(max_length=255)
    company_name = models.CharField(max_length=255)
    location = models.CharField(max_length=255, null=True, blank=True)
    description = models.TextField(null=True, blank=True)
    job_url = models.URLField(unique=True)
    source = models.CharField(max_length=100, null=True, blank=True)
    posted_date = models.DateTimeField(null=True, blank=True)
    application_deadline = models.DateTimeField(null=True, blank=True)
    salary_range = models.CharField(max_length=100, null=True, blank=True)
    employment_type = models.CharField(max_length=100, null=True, blank=True)
    employer = models.ForeignKey(Employer, on_delete=models.CASCADE, null=True, blank=True, db_column='employer_id')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'jobs'
        managed = False  # Use existing table
    
    def __str__(self):
        return f"{self.title} at {self.company_name}"


class CV(models.Model):
    """CV/Resume model with versioning."""
    title = models.CharField(max_length=255)
    version = models.IntegerField(default=1)
    file_path = models.CharField(max_length=500, null=True, blank=True)
    content = models.TextField(null=True, blank=True)
    skills = models.TextField(null=True, blank=True)
    education = models.TextField(null=True, blank=True)
    experience = models.TextField(null=True, blank=True)
    matching_score = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'cvs'
        managed = False  # Use existing table
    
    def __str__(self):
        return f"{self.title} (v{self.version})"


class Application(models.Model):
    """Application tracking model."""
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('under_review', 'Under Review'),
        ('interview_scheduled', 'Interview Scheduled'),
        ('interview_completed', 'Interview Completed'),
        ('offer_received', 'Offer Received'),
        ('offer_accepted', 'Offer Accepted'),
        ('rejected', 'Rejected'),
        ('withdrawn', 'Withdrawn'),
    ]
    
    job = models.ForeignKey(Job, on_delete=models.CASCADE, db_column='job_id')
    cv = models.ForeignKey(CV, on_delete=models.CASCADE, db_column='cv_id')
    status = models.CharField(max_length=50, choices=STATUS_CHOICES, default='draft')
    application_date = models.DateField(null=True, blank=True)
    notes = models.TextField(null=True, blank=True)
    follow_up_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'applications'
        managed = False  # Use existing table
    
    def __str__(self):
        return f"Application #{self.id} - {self.job.title} ({self.status})"
