from django.urls import path
from . import views
from Support.views import inquiries_api

urlpatterns = [
    path('', views.admin_dashboard, name='admin_dashboard'),
    path('inquiries/api/', inquiries_api, name='inquiries_api'),
    path('users/', views.manage_users, name='manage_users'),
    path('users/<int:user_id>/toggle/', views.toggle_user_active, name='toggle_user_active'),
    path('users/<int:user_id>/delete/', views.delete_user, name='delete_user'),
    path('properties/', views.manage_properties, name='manage_properties'),
    path('properties/<int:property_id>/edit/', views.edit_property, name='edit_property'),
    path('properties/<int:property_id>/delete/', views.delete_property, name='delete_property'),
    path('tenants/', views.manage_tenants, name='manage_tenants'),
    path('tenants/<int:tenant_id>/edit/', views.edit_tenant, name='edit_tenant'),
    path('tenants/<int:tenant_id>/delete/', views.delete_tenant, name='delete_tenant'),
    path('inquiries/', views.manage_inquiries, name='manage_inquiries'),
    path('inquiries/<int:inquiry_id>/status/', views.update_inquiry_status, name='update_inquiry_status'),
    path('inquiries/<int:inquiry_id>/delete/', views.delete_inquiry, name='delete_inquiry'),
]
