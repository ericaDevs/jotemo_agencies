from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/agent/', views.agent_dashboard, name='agent_dashboard'),
    path('dashboard/agent/properties/', views.agent_properties, name='agent_properties'),
    path('dashboard/agent/properties/<int:property_id>/status/', views.agent_update_property_status, name='agent_update_property_status'),
    path('dashboard/agent/tenants/', views.agent_tenants, name='agent_tenants'),
    path('dashboard/agent/tenants/<int:tenant_id>/mark-paid/', views.mark_tenant_paid, name='mark_tenant_paid'),
    path('dashboard/agent/tenants/<int:tenant_id>/remind/', views.send_tenant_reminder, name='send_tenant_reminder'),
    path('dashboard/agent/tenants/remind-all/', views.send_all_reminders, name='send_all_reminders'),
    path('dashboard/agent/api/tenants/<int:tenant_id>/remind/', views.api_send_tenant_reminder, name='api_send_tenant_reminder'),
    path('dashboard/agent/api/tenants/remind-all/', views.api_send_all_reminders, name='api_send_all_reminders'),
    path('dashboard/agent/inquiries/', views.agent_inquiries, name='agent_inquiries'),
    path('dashboard/agent/inquiries/<int:inquiry_id>/status/', views.agent_update_inquiry_status, name='agent_update_inquiry_status'),
]
