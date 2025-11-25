"""
Django REST Framework views for the job database API.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django.db import connection
from django.db.models import Q, Count, Avg
from django.utils import timezone
from datetime import datetime

from .models import Job, Employer, CV, Application
from .serializers import (
    JobSerializer, JobListSerializer, EmployerSerializer,
    CVSerializer, ApplicationSerializer, ApplicationCreateSerializer
)
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import get_connection
from cv_manager import CVManager
from application_manager import ApplicationManager
from main import scrape_jobs as scrape_jobs_func, scrape_employers as scrape_employers_func


class JobViewSet(viewsets.ModelViewSet):
    """ViewSet for Job model."""
    queryset = Job.objects.all()
    serializer_class = JobSerializer
    
    def get_serializer_class(self):
        if self.action == 'list':
            return JobListSerializer
        return JobSerializer
    
    def get_queryset(self):
        queryset = Job.objects.all()
        
        # Filter by search query
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(company_name__icontains=search) |
                Q(description__icontains=search)
            )
        
        # Filter by source
        source = self.request.query_params.get('source', None)
        if source:
            queryset = queryset.filter(source=source)
        
        # Filter by location
        location = self.request.query_params.get('location', None)
        if location:
            queryset = queryset.filter(location__icontains=location)
        
        # Filter by company
        company = self.request.query_params.get('company', None)
        if company:
            queryset = queryset.filter(company_name__icontains=company)
        
        # Order by date (newest first)
        queryset = queryset.order_by('-created_at')
        
        return queryset
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get job statistics."""
        total_jobs = Job.objects.count()
        
        # Jobs by source
        jobs_by_source = Job.objects.values('source').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Recent jobs (last 7 days)
        seven_days_ago = timezone.now() - timezone.timedelta(days=7)
        recent_jobs = Job.objects.filter(created_at__gte=seven_days_ago).count()
        
        return Response({
            'total_jobs': total_jobs,
            'jobs_by_source': list(jobs_by_source),
            'recent_jobs': recent_jobs,
        })


class EmployerViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Employer model (read-only)."""
    queryset = Employer.objects.all()
    serializer_class = EmployerSerializer
    
    def get_queryset(self):
        queryset = Employer.objects.all()
        
        # Filter by search query
        search = self.request.query_params.get('search', None)
        if search:
            queryset = queryset.filter(
                Q(name__icontains=search) |
                Q(industry__icontains=search)
            )
        
        # Filter by industry
        industry = self.request.query_params.get('industry', None)
        if industry:
            queryset = queryset.filter(industry__icontains=industry)
        
        return queryset.order_by('name')


class CVViewSet(viewsets.ModelViewSet):
    """ViewSet for CV model."""
    queryset = CV.objects.all()
    serializer_class = CVSerializer
    
    def get_queryset(self):
        queryset = CV.objects.all()
        
        # Filter by title
        title = self.request.query_params.get('title', None)
        if title:
            queryset = queryset.filter(title__icontains=title)
        
        return queryset.order_by('-created_at')
    
    @action(detail=True, methods=['post'])
    def match_jobs(self, request, pk=None):
        """Match a CV to jobs."""
        try:
            cv = self.get_object()
            manager = CVManager()
            
            limit = request.data.get('limit', 10)
            matches = manager.match_cv_to_jobs(cv.id, limit=limit)
            
            # Format matches for API response
            formatted_matches = []
            for match in matches:
                job_data = match.get('job', {})
                # Convert job dict to proper format
                job_id = job_data.get('id') if job_data else None
                matched_skills = match.get('matched_skills', [])
                score = match.get('score', 0.0)
                score_breakdown = match.get('score_breakdown', {
                    'skill_matches': 0.0,
                    'title_keywords': 0.0,
                    'description_keywords': 0.0,
                    'company_match': 0.0
                })
                
                formatted_matches.append({
                    'job_id': job_id,
                    'job_title': job_data.get('title', '') if job_data else '',
                    'company_name': job_data.get('company_name', '') if job_data else '',
                    'location': job_data.get('location', '') if job_data else '',
                    'description': job_data.get('description', '') if job_data else '',
                    'job_url': job_data.get('job_url', '') if job_data else '',
                    'source': job_data.get('source', '') if job_data else '',
                    'posted_date': job_data.get('posted_date', '') if job_data else '',
                    'application_deadline': job_data.get('application_deadline', '') if job_data else '',
                    'salary_range': job_data.get('salary_range', '') if job_data else '',
                    'employment_type': job_data.get('employment_type', '') if job_data else '',
                    'match_score': score,
                    'matched_skills': matched_skills,
                    'score_breakdown': score_breakdown
                })
            
            return Response({
                'cv_id': cv.id,
                'cv_title': cv.title,
                'matches': formatted_matches,
                'total_matches': len(formatted_matches)
            })
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class ApplicationViewSet(viewsets.ModelViewSet):
    """ViewSet for Application model."""
    queryset = Application.objects.all()
    serializer_class = ApplicationSerializer
    
    def get_serializer_class(self):
        if self.action == 'create':
            return ApplicationCreateSerializer
        return ApplicationSerializer
    
    def get_queryset(self):
        queryset = Application.objects.select_related('job', 'cv').all()
        
        # Filter by status
        status_filter = self.request.query_params.get('status', None)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Filter by job_id
        job_id = self.request.query_params.get('job_id', None)
        if job_id:
            queryset = queryset.filter(job_id=job_id)
        
        # Filter by cv_id
        cv_id = self.request.query_params.get('cv_id', None)
        if cv_id:
            queryset = queryset.filter(cv_id=cv_id)
        
        return queryset.order_by('-created_at')
    
    def create(self, request, *args, **kwargs):
        """Create a new application."""
        serializer = ApplicationCreateSerializer(data=request.data)
        if serializer.is_valid():
            manager = ApplicationManager()
            app = manager.add_application(
                job_id=serializer.validated_data['job_id'],
                cv_id=serializer.validated_data['cv_id'],
                status=serializer.validated_data.get('status', 'draft'),
                notes=serializer.validated_data.get('notes'),
            )
            if app:
                return Response(ApplicationSerializer(app).data, status=status.HTTP_201_CREATED)
            return Response({'error': 'Failed to create application'}, status=status.HTTP_400_BAD_REQUEST)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['patch'])
    def update_status(self, request, pk=None):
        """Update application status."""
        application = self.get_object()
        new_status = request.data.get('status')
        notes = request.data.get('notes')
        
        if not new_status:
            return Response({'error': 'Status is required'}, status=status.HTTP_400_BAD_REQUEST)
        
        manager = ApplicationManager()
        result = manager.update_application_status(
            application_id=application.id,
            status=new_status,
            notes=notes
        )
        
        if result:
            return Response(ApplicationSerializer(result).data)
        return Response({'error': 'Failed to update status'}, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def statistics(self, request):
        """Get application statistics."""
        manager = ApplicationManager()
        stats = manager.get_statistics()
        
        return Response(stats)


class ScrapingView(APIView):
    """View for triggering job scraping."""
    
    def post(self, request):
        """Trigger job scraping."""
        sources = request.data.get('sources', ['remoteok'])
        query = request.data.get('query', '')
        location = request.data.get('location', '')
        max_results = request.data.get('max_results', 10)
        
        if isinstance(sources, str):
            sources = [s.strip() for s in sources.split(',')]
        
        try:
            # Note: This runs synchronously - for production, use Celery/tasks
            scrape_jobs_func(
                sources=sources,
                query=query,
                location=location,
                max_results=max_results
            )
            
            return Response({
                'message': f'Scraping completed for sources: {", ".join(sources)}',
                'sources': sources,
                'query': query,
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class EmployerScrapingView(APIView):
    """View for triggering employer data scraping."""
    
    def post(self, request):
        """Trigger employer scraping."""
        max_companies = request.data.get('max_companies', 20)
        
        try:
            scrape_employers_func(max_companies=max_companies)
            
            return Response({
                'message': f'Employer scraping completed for {max_companies} companies',
                'max_companies': max_companies,
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


class DashboardView(APIView):
    """View for dashboard statistics."""
    
    def get(self, request):
        """Get dashboard statistics."""
        try:
            # Get a fresh connection for this thread
            conn = get_connection()
            cursor = conn.cursor()
            
            # Get counts
            cursor.execute('SELECT COUNT(*) FROM jobs')
            total_jobs = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM employers')
            total_employers = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM cvs')
            total_cvs = cursor.fetchone()[0]
            
            cursor.execute('SELECT COUNT(*) FROM applications')
            total_applications = cursor.fetchone()[0]
            
            # Get recent jobs
            cursor.execute('''
                SELECT id, title, company_name, source, created_at 
                FROM jobs 
                ORDER BY created_at DESC 
                LIMIT 5
            ''')
            recent_jobs = [
                {
                    'id': row[0],
                    'title': row[1],
                    'company_name': row[2],
                    'source': row[3],
                    'created_at': row[4],
                }
                for row in cursor.fetchall()
            ]
            
            # Get application statistics
            manager = ApplicationManager()
            app_stats = manager.get_statistics()
            
            return Response({
                'total_jobs': total_jobs,
                'total_employers': total_employers,
                'total_cvs': total_cvs,
                'total_applications': total_applications,
                'recent_jobs': recent_jobs,
                'application_statistics': app_stats,
            })
        except Exception as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
