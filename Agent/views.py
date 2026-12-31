import json
import urllib.error
import urllib.request

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render

from django.utils import timezone
from Properties.models import Property
from Support.models import Inquiry
from Tenancy.models import RentPayment, Tenant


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
    return Property.objects.all()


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
    api_key = getattr(settings, 'BREVO_API_KEY', '')
    if api_key:
        payload = {
            'sender': {
                'name': getattr(settings, 'BREVO_SENDER_NAME', 'Jotemo Agencies'),
                'email': getattr(settings, 'BREVO_SENDER_EMAIL', 'info@jotemoagencies.co.ke'),
            },
            'to': [{'email': tenant.email, 'name': tenant.full_name}],
            'subject': subject,
            'textContent': body,
        }
        req = urllib.request.Request(
            'https://api.brevo.com/v3/smtp/email',
            data=json.dumps(payload).encode('utf-8'),
            headers={
                'accept': 'application/json',
                'content-type': 'application/json',
                'api-key': api_key,
            },
            method='POST',
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode('utf-8') or '{}')
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode('utf-8', errors='replace')
            raise RuntimeError(f'Brevo API error ({exc.code}): {detail}') from exc

    send_mail(
        subject=subject,
        message=body,
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[tenant.email],
        fail_silently=False,
    )
    return {'status': 'sent_via_smtp'}


def api_send_tenant_reminder(request, tenant_id):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        return JsonResponse({'ok': False, 'error': 'Unauthorized'}, status=403)
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'POST required'}, status=405)

    tenant = get_object_or_404(Tenant, pk=tenant_id)
    if not tenant.email:
        return JsonResponse({
            'ok': False,
            'error': f'{tenant.full_name} does not have an email address on file.',
        }, status=400)

    try:
        result = _send_rent_due_email(tenant)
        return JsonResponse({
            'ok': True,
            'message': f'Reminder sent to {tenant.full_name} ({tenant.email}).',
            'brevo': result,
        })
    except Exception as exc:
        return JsonResponse({'ok': False, 'error': str(exc)}, status=502)


def api_send_all_reminders(request):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        return JsonResponse({'ok': False, 'error': 'Unauthorized'}, status=403)
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'error': 'POST required'}, status=405)

    current_month = timezone.now().date().replace(day=1)
    paid_tenant_ids = set(
        RentPayment.objects.filter(month=current_month, status='Paid').values_list('tenant_id', flat=True)
    )
    unpaid_tenants = (
        Tenant.objects.select_related('property')
        .filter(status='Active')
        .exclude(id__in=paid_tenant_ids)
    )

    sent = 0
    failed = 0
    skipped_no_email = 0
    errors = []

    for tenant in unpaid_tenants:
        if not tenant.email:
            skipped_no_email += 1
            continue
        try:
            _send_rent_due_email(tenant)
            sent += 1
        except Exception as exc:
            failed += 1
            errors.append(f'{tenant.full_name}: {exc}')

    return JsonResponse({
        'ok': failed == 0,
        'sent': sent,
        'failed': failed,
        'skipped_paid': len(paid_tenant_ids),
        'skipped_no_email': skipped_no_email,
        'errors': errors,
        'message': (
            f'Sent {sent} reminder(s) for {current_month:%B %Y}. '
            f'Skipped {len(paid_tenant_ids)} paid, {skipped_no_email} missing email.'
            + (f' Failed: {failed}.' if failed else '')
        ),
    }, status=200 if failed == 0 else 207)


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

    today = timezone.now().date()
    current_month = today.replace(day=1)

    tenants = Tenant.objects.select_related('property').all()
    payments_map = {
        p.tenant_id: p
        for p in RentPayment.objects.filter(month=current_month)
    }

    tenant_rows = []
    paid_count = 0
    unpaid_count = 0
    total_collected = 0
    total_due = 0

    for t in tenants:
        payment = payments_map.get(t.id)
        is_paid = payment is not None and payment.status == 'Paid'
        if t.status == 'Active':
            if is_paid:
                paid_count += 1
                total_collected += payment.amount_paid
            else:
                unpaid_count += 1
                total_due += t.rent_amount
        tenant_rows.append({
            'tenant': t,
            'payment': payment,
            'is_paid': is_paid,
        })

    return render(request, 'agent/tenants.html', {
        'tenant_rows': tenant_rows,
        'current_month_label': current_month.strftime('%B %Y'),
        'total_tenants': tenants.count(),
        'paid_count': paid_count,
        'unpaid_count': unpaid_count,
        'total_collected': total_collected,
        'total_due': total_due,
    })


@login_required(login_url='login')
def mark_tenant_paid(request, tenant_id):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'Access denied.')
        return redirect('login')

    if request.method == 'POST':
        tenant = get_object_or_404(Tenant, pk=tenant_id)
        current_month = timezone.now().date().replace(day=1)
        reference = request.POST.get('reference', '').strip()

        payment, _ = RentPayment.objects.get_or_create(
            tenant=tenant,
            month=current_month,
            defaults={'amount_due': tenant.rent_amount},
        )
        if payment.status == 'Paid':
            payment.status = 'Unpaid'
            payment.amount_paid = 0
            payment.paid_at = None
            payment.reference = ''
            payment.save()
            messages.success(request, f'{tenant.full_name} marked as Unpaid for {current_month:%B %Y}.')
        else:
            payment.status = 'Paid'
            payment.amount_due = tenant.rent_amount
            payment.amount_paid = tenant.rent_amount
            payment.paid_at = timezone.now()
            payment.reference = reference
            payment.save()
            messages.success(request, f'{tenant.full_name} marked as Paid for {current_month:%B %Y}.')
    return redirect('agent_tenants')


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
        current_month = timezone.now().date().replace(day=1)
        paid_tenant_ids = RentPayment.objects.filter(
            month=current_month,
            status='Paid',
        ).values_list('tenant_id', flat=True)

        unpaid_tenants = (
            Tenant.objects.select_related('property')
            .filter(status='Active')
            .exclude(id__in=paid_tenant_ids)
        )

        sent = 0
        skipped_no_email = 0
        for tenant in unpaid_tenants:
            if not tenant.email:
                skipped_no_email += 1
                continue
            _send_rent_due_email(tenant)
            sent += 1

        skipped_paid = len(set(paid_tenant_ids))
        if sent:
            msg = f'Sent {sent} reminder email(s) to unpaid tenants for {current_month:%B %Y}.'
            if skipped_paid:
                msg += f' Skipped {skipped_paid} already-paid tenant(s).'
            if skipped_no_email:
                msg += f' Skipped {skipped_no_email} without an email.'
            messages.success(request, msg)
        else:
            messages.success(request, f'No unpaid active tenants with email addresses for {current_month:%B %Y}.')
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
