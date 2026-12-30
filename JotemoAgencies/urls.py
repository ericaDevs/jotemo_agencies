from django.contrib import admin
from django.urls import path, include
from . import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('about/', views.about, name='about'),
    path('properties/', include('Properties.urls')),
    path('contacts/', include('Support.urls')),
    path('dashboard/admin/', include('Admin.urls')),
    path('', include('Agent.urls')),
]
