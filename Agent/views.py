from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from Properties.models import Property
from Support.models import Inquiry
from Tenancy.models import Tenant


def is_admin_user(user):
    return (
        user.is_authenticated
        and (
            user.is_superuser
            or user.is_staff
            or user.groups.filter(name='Admin').exists()
        )
    )


def is_agent_user(user):
    return (
        user.is_authenticated
        and user.groups.filter(name='Agent').exists()
    )


def _agent_properties_qs(user):
    if is_admin_user(user):
        return Property.objects.all()
    return Property.objects.filter(Q(assigned_agent=user) | Q(assigned_agent__isnull=True))


def _agent_inquiries_qs(user):
    if is_admin_user(user):
        return Inquiry.objects.select_related('property').all()
    return Inquiry.objects.select_related('property').filter(
        Q(assigned_agent=user) | Q(assigned_agent__isnull=True)
    )


def _send_rent_due_email(tenant):
    property_name = tenant.property.title if tenant.property else 'your rental unit'
    unit_info = f' (Unit {tenant.unit_number})' if tenant.unit_number else ''
    subject = f'Monthly Rent Due Reminder — {property_name}'
    body = (
        f'Hello {tenant.full_name},\n\n'
        f'This is a friendly reminder from Jotemo Agencies that your monthly rent '
        f'for {property_name}{unit_info} is now due.\n\n'
        f'Amount Due: KES {tenant.rent_amount:,.0f}\n\n'
        f'If you have already made this payment, please disregard this notice. '
        f'For any questions or payment confirmation, reply to this email or call '
        f'+254 712 345 678.\n\n'
        f'Warm regards,\n'
        f'Jotemo Agencies Ltd\n'
        f'Kenyatta Avenue, Naivasha Town'
    )
    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[tenant.email],
        fail_silently=False,
    )


def login_view(request):
    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=identifier, password=password)

        if user is None and '@' in identifier:
            from django.contrib.auth.models import User
            try:
                user_obj = User.objects.get(email__iexact=identifier)
                user = authenticate(request, username=user_obj.username, password=password)
            except User.DoesNotExist:
                user = None

        if user is not None:
            if not user.is_active:
                messages.error(request, 'This account has been deactivated. Contact an administrator.')
                return render(request, 'auth/login.html')

            if is_admin_user(user):
                request._session_cookie_name = 'admin_sessionid'
                login(request, user)
                return redirect('admin_dashboard')
            elif is_agent_user(user):
                request._session_cookie_name = 'agent_sessionid'
                login(request, user)
                return redirect('agent_dashboard')
            else:
                messages.error(request, 'Your account does not have an Admin or Agent role assigned.')
                return render(request, 'auth/login.html')
        else:
            messages.error(request, 'Invalid username/email or password.')

    return render(request, 'auth/login.html')


def logout_view(request):
    role = request.GET.get('role')
    if role == 'agent':
        request._session_cookie_name = 'agent_sessionid'
    elif role == 'admin':
        request._session_cookie_name = 'admin_sessionid'
    logout(request)
    messages.success(request, 'You have been signed out.')
    return redirect('login')


@login_required(login_url='login')
def agent_dashboard(request):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'You do not have permission to access the Agent dashboard.')
        return redirect('login')

    properties = _agent_properties_qs(request.user)
    inquiries = _agent_inquiries_qs(request.user)
    active_tenants = Tenant.objects.filter(status='Active')
    total_rent_due = active_tenants.aggregate(total=Sum('rent_amount'))['total'] or 0

    return render(request, 'agent/overview.html', {
        'total_properties': properties.count(),
        'active_tenants_count': active_tenants.count(),
        'open_inquiries_count': inquiries.exclude(status='Resolved').count(),
        'total_rent_due': total_rent_due,
        'recent_properties': properties[:5],
        'recent_inquiries': inquiries[:5],
    })


@login_required(login_url='login')
def agent_properties(request):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    properties = _agent_properties_qs(request.user)
    return render(request, 'agent/properties.html', {
        'properties': properties,
        'total_properties': properties.count(),
        'available_count': properties.filter(status='Available').count(),
        'occupied_count': properties.filter(status='Occupied').count(),
        'status_choices': Property.STATUS_CHOICES,
    })


@login_required(login_url='login')
def agent_update_property_status(request, property_id):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    if request.method == 'POST':
        prop = get_object_or_404(Property, pk=property_id)
        new_status = request.POST.get('status')
        if new_status in dict(Property.STATUS_CHOICES):
            prop.status = new_status
            prop.save()
            messages.success(request, f'"{prop.title}" status updated to {new_status}.')
    return redirect('agent_properties')


@login_required(login_url='login')
def agent_tenants(request):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    tenants = Tenant.objects.select_related('property').all()
    active_tenants = tenants.filter(status='Active')
    total_rent = active_tenants.aggregate(total=Sum('rent_amount'))['total'] or 0
    with_email_count = active_tenants.exclude(email='').count()

    return render(request, 'agent/tenants.html', {
        'tenants': tenants,
        'total_tenants': tenants.count(),
        'active_count': active_tenants.count(),
        'with_email_count': with_email_count,
        'total_rent': total_rent,
    })


@login_required(login_url='login')
def send_tenant_reminder(request, tenant_id):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    if request.method == 'POST':
        tenant = get_object_or_404(Tenant, pk=tenant_id)
        if not tenant.email:
            messages.error(request, f'{tenant.full_name} does not have an email address on file.')
        else:
            try:
                _send_rent_due_email(tenant)
                messages.success(request, f'Monthly rent reminder sent to {tenant.full_name} ({tenant.email}).')
            except Exception as exc:
                messages.error(request, f'Failed to send email to {tenant.full_name}: {exc}')
    return redirect('agent_tenants')


@login_required(login_url='login')
def send_all_reminders(request):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    if request.method == 'POST':
        active_tenants = Tenant.objects.select_related('property').filter(status='Active')
        sent = 0
        skipped = 0
        for tenant in active_tenants:
            if not tenant.email:
                skipped += 1
                continue
            _send_rent_due_email(tenant)
            sent += 1

        if sent:
            msg = f'Sent {sent} monthly rent reminder email(s).'
            if skipped:
                msg += f' Skipped {skipped} tenant(s) without an email address.'
            messages.success(request, msg)
        else:
            messages.error(request, 'No active tenants with email addresses found.')
    return redirect('agent_tenants')


@login_required(login_url='login')
def agent_inquiries(request):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    inquiries = _agent_inquiries_qs(request.user)
    return render(request, 'agent/inquiries.html', {
        'inquiries': inquiries,
        'total_inquiries': inquiries.count(),
        'new_count': inquiries.filter(status='New').count(),
        'assigned_count': inquiries.filter(status='Assigned').count(),
        'resolved_count': inquiries.filter(status='Resolved').count(),
        'status_choices': Inquiry.STATUS_CHOICES,
    })


@login_required(login_url='login')
def agent_update_inquiry_status(request, inquiry_id):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    if request.method == 'POST':
        inquiry = get_object_or_404(Inquiry, pk=inquiry_id)
        new_status = request.POST.get('status')
        if new_status in dict(Inquiry.STATUS_CHOICES):
            inquiry.status = new_status
            inquiry.save()
            messages.success(request, f'Inquiry from "{inquiry.full_name}" marked as {new_status}.')
    return redirect('agent_inquiries')
