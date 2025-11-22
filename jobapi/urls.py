"""
URL configuration for jobapi project.
"""
from django.contrib import admin
from django.urls import path, include
from rest_framework import routers
from api import views

# Create router and register viewsets
router = routers.DefaultRouter()
router.register(r'jobs', views.JobViewSet, basename='job')
router.register(r'employers', views.EmployerViewSet, basename='employer')
router.register(r'cvs', views.CVViewSet, basename='cv')
router.register(r'applications', views.ApplicationViewSet, basename='application')

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/', include(router.urls)),
    path('api/scrape/jobs/', views.ScrapingView.as_view(), name='scrape-jobs'),
    path('api/scrape/employers/', views.EmployerScrapingView.as_view(), name='scrape-employers'),
    path('api/dashboard/', views.DashboardView.as_view(), name='dashboard'),
]
