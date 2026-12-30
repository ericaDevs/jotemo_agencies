from django.urls import path
from . import views

urlpatterns = [
    path('', views.contacts, name='contacts'),
    path('api/inquiries/', views.inquiries_api, name='inquiries_api'),
]
