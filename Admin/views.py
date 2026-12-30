from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.db.models import Q, Sum
from django.shortcuts import get_object_or_404, redirect, render

from Agent.views import is_admin_user
from Properties.models import Property, PropertyImage
from Support.models import Inquiry
from Tenancy.models import Tenant


def _get_role_groups():
    admin_group, _ = Group.objects.get_or_create(name='Admin')
    agent_group, _ = Group.objects.get_or_create(name='Agent')
    return admin_group, agent_group


def _get_user_role(user):
    if user.is_superuser or user.is_staff or user.groups.filter(name='Admin').exists():
        return 'Admin'
    if user.groups.filter(name='Agent').exists():
        return 'Agent'
    return 'Unassigned'


@login_required(login_url='login')
def admin_dashboard(request):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required to view this page.')
        return redirect('agent_dashboard')

    total_properties = Property.objects.count()
    occupied_properties = Property.objects.filter(status='Occupied').count()
    active_tenants = Tenant.objects.filter(status='Active').count()
    pending_inquiries = Inquiry.objects.filter(status='New').count()
    recent_properties = Property.objects.all()[:5]
    recent_inquiries = Inquiry.objects.select_related('property')[:5]

    return render(request, 'dashboard/overview.html', {
        'total_properties': total_properties,
        'occupied_properties': occupied_properties,
        'active_tenants': active_tenants,
        'pending_inquiries': pending_inquiries,
        'recent_properties': recent_properties,
        'recent_inquiries': recent_inquiries,
    })


# ── Staff & Agents Module ─────────────────────────────────────────
@login_required(login_url='login')
def manage_users(request):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required to manage users.')
        return redirect('agent_dashboard')

    admin_group, agent_group = _get_role_groups()

    if request.method == 'POST':
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        password = request.POST.get('password', '')
        role = request.POST.get('role', 'Agent')

        if not username or not password:
            messages.error(request, 'Username and password are required.')
        elif User.objects.filter(username__iexact=username).exists():
            messages.error(request, f'Username "{username}" is already taken.')
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            if role == 'Admin':
                user.is_staff = True
                user.save()
                user.groups.add(admin_group)
            else:
                user.groups.add(agent_group)
            messages.success(request, f'{role} account "{username}" created successfully.')
            return redirect('manage_users')

    users_qs = User.objects.all().order_by('-date_joined')
    users_with_roles = [
        {'user': u, 'role': _get_user_role(u)}
        for u in users_qs
    ]

    admin_count = User.objects.filter(
        Q(is_superuser=True) | Q(is_staff=True) | Q(groups__name='Admin')
    ).distinct().count()
    agent_count = User.objects.filter(groups__name='Agent').distinct().count()
    active_count = User.objects.filter(is_active=True).count()

    return render(request, 'dashboard/users.html', {
        'users_with_roles': users_with_roles,
        'total_users': users_qs.count(),
        'admin_count': admin_count,
        'agent_count': agent_count,
        'active_count': active_count,
    })


@login_required(login_url='login')
def toggle_user_active(request, user_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        target = get_object_or_404(User, pk=user_id)
        if target == request.user:
            messages.error(request, 'You cannot deactivate your own account.')
        else:
            target.is_active = not target.is_active
            target.save()
            status = 'activated' if target.is_active else 'deactivated'
            messages.success(request, f'Account "{target.username}" has been {status}.')
    return redirect('manage_users')


@login_required(login_url='login')
def delete_user(request, user_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        target = get_object_or_404(User, pk=user_id)
        if target == request.user:
            messages.error(request, 'You cannot delete your own account.')
        else:
            username = target.username
            target.delete()
            messages.success(request, f'Account "{username}" has been deleted.')
    return redirect('manage_users')


# ── Properties Module ─────────────────────────────────────────────
@login_required(login_url='login')
def manage_properties(request):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        location = request.POST.get('location', 'Milimani')
        property_type = request.POST.get('property_type', 'House')
        listing_type = request.POST.get('listing_type', 'Rent')
        price_raw = request.POST.get('price', '0').strip()
        status = request.POST.get('status', 'Available')
        bedrooms = int(request.POST.get('bedrooms') or 0)
        bathrooms = int(request.POST.get('bathrooms') or 0)
        size_label = request.POST.get('size_label', '').strip()
        assigned_caretaker = (request.POST.get('caretaker_name') or request.POST.get('assigned_caretaker') or '').strip()

        try:
            price = Decimal(price_raw)
        except InvalidOperation:
            price = Decimal('0')

        if not title:
            messages.error(request, 'Property title is required.')
        else:
            prop = Property.objects.create(
                title=title,
                location=location,
                property_type=property_type,
                listing_type=listing_type,
                price=price,
                status=status,
                bedrooms=bedrooms,
                bathrooms=bathrooms,
                size_label=size_label,
                assigned_caretaker=assigned_caretaker,
            )
            uploaded_images = request.FILES.getlist('images')[:20]
            for img in uploaded_images:
                PropertyImage.objects.create(property=prop, image=img)
            messages.success(request, f'Property "{title}" added successfully.')
            return redirect('manage_properties')

    properties = Property.objects.prefetch_related('images').all()
    agents = User.objects.filter(
        Q(is_superuser=True) | Q(is_staff=True) | Q(groups__name__in=['Admin', 'Agent'])
    ).distinct()

    return render(request, 'dashboard/properties.html', {
        'properties': properties,
        'agents': agents,
        'total_properties': properties.count(),
        'available_count': properties.filter(status='Available').count(),
        'occupied_count': properties.filter(status='Occupied').count(),
        'reserved_sold_count': properties.filter(status__in=['Reserved', 'Sold']).count(),
        'locations': Property.LOCATIONS,
        'property_types': Property.PROPERTY_TYPES,
        'listing_types': Property.LISTING_TYPES,
        'status_choices': Property.STATUS_CHOICES,
    })


@login_required(login_url='login')
def edit_property(request, property_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    prop = get_object_or_404(Property, pk=property_id)
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        location = request.POST.get('location', prop.location)
        property_type = request.POST.get('property_type', prop.property_type)
        listing_type = request.POST.get('listing_type', prop.listing_type)
        price_raw = request.POST.get('price', str(prop.price)).strip()
        status = request.POST.get('status', prop.status)
        bedrooms = int(request.POST.get('bedrooms') or 0)
        bathrooms = int(request.POST.get('bathrooms') or 0)
        size_label = request.POST.get('size_label', '').strip()
        assigned_caretaker = (request.POST.get('caretaker_name') or request.POST.get('assigned_caretaker') or '').strip()

        try:
            price = Decimal(price_raw)
        except InvalidOperation:
            price = prop.price

        if not title:
            messages.error(request, 'Property title is required.')
        else:
            prop.title = title
            prop.location = location
            prop.property_type = property_type
            prop.listing_type = listing_type
            prop.price = price
            prop.status = status
            prop.bedrooms = bedrooms
            prop.bathrooms = bathrooms
            prop.size_label = size_label
            prop.assigned_caretaker = assigned_caretaker
            prop.save()
            existing_count = prop.images.count()
            remaining_slots = max(0, 20 - existing_count)
            uploaded_images = request.FILES.getlist('images')[:remaining_slots]
            for img in uploaded_images:
                PropertyImage.objects.create(property=prop, image=img)
            messages.success(request, f'Property "{title}" updated successfully.')
    return redirect('manage_properties')


@login_required(login_url='login')
def delete_property(request, property_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        prop = get_object_or_404(Property, pk=property_id)
        title = prop.title
        prop.delete()
        messages.success(request, f'Property "{title}" deleted.')
    return redirect('manage_properties')


# ── Tenants Module ────────────────────────────────────────────────
@login_required(login_url='login')
def manage_tenants(request):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        property_id = request.POST.get('property') or None
        unit_number = request.POST.get('unit_number', '').strip()
        rent_raw = request.POST.get('rent_amount', '0').strip()
        lease_start = request.POST.get('lease_start') or None
        status = request.POST.get('status', 'Active')

        try:
            rent_amount = Decimal(rent_raw)
        except InvalidOperation:
            rent_amount = Decimal('0')

        if not full_name or not phone:
            messages.error(request, 'Tenant full name and phone number are required.')
        else:
            prop = Property.objects.filter(pk=property_id).first() if property_id else None
            Tenant.objects.create(
                full_name=full_name,
                phone=phone,
                email=email,
                property=prop,
                unit_number=unit_number,
                rent_amount=rent_amount,
                lease_start=lease_start,
                status=status,
            )
            messages.success(request, f'Tenant "{full_name}" added successfully.')
            return redirect('manage_tenants')

    tenants = Tenant.objects.select_related('property').all()
    properties = Property.objects.all()
    total_rent = tenants.filter(status='Active').aggregate(total=Sum('rent_amount'))['total'] or 0

    return render(request, 'dashboard/tenants.html', {
        'tenants': tenants,
        'properties': properties,
        'total_tenants': tenants.count(),
        'active_count': tenants.filter(status='Active').count(),
        'pending_count': tenants.filter(status='Pending').count(),
        'total_rent': total_rent,
        'status_choices': Tenant.STATUS_CHOICES,
    })


@login_required(login_url='login')
def edit_tenant(request, tenant_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    tenant = get_object_or_404(Tenant, pk=tenant_id)
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        email = request.POST.get('email', '').strip()
        property_id = request.POST.get('property') or None
        unit_number = request.POST.get('unit_number', '').strip()
        rent_raw = request.POST.get('rent_amount', str(tenant.rent_amount)).strip()
        lease_start = request.POST.get('lease_start') or None
        status = request.POST.get('status', tenant.status)

        try:
            rent_amount = Decimal(rent_raw)
        except InvalidOperation:
            rent_amount = tenant.rent_amount

        if not full_name or not phone:
            messages.error(request, 'Tenant full name and phone number are required.')
        else:
            tenant.full_name = full_name
            tenant.phone = phone
            tenant.email = email
            tenant.property = Property.objects.filter(pk=property_id).first() if property_id else None
            tenant.unit_number = unit_number
            tenant.rent_amount = rent_amount
            tenant.lease_start = lease_start
            tenant.status = status
            tenant.save()
            messages.success(request, f'Tenant "{full_name}" updated successfully.')
    return redirect('manage_tenants')


@login_required(login_url='login')
def delete_tenant(request, tenant_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        tenant = get_object_or_404(Tenant, pk=tenant_id)
        name = tenant.full_name
        tenant.delete()
        messages.success(request, f'Tenant "{name}" deleted.')
    return redirect('manage_tenants')


# ── Inquiries Module ──────────────────────────────────────────────
@login_required(login_url='login')
def manage_inquiries(request):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        property_id = request.POST.get('property') or None
        message = request.POST.get('message', '').strip()
        status = request.POST.get('status', 'New')
        assigned_caretaker = (request.POST.get('caretaker_name') or request.POST.get('assigned_caretaker') or '').strip()

        if not full_name or not message:
            messages.error(request, 'Name and message are required.')
        else:
            prop = Property.objects.filter(pk=property_id).first() if property_id else None
            agent = User.objects.filter(pk=agent_id).first() if agent_id else None
            Inquiry.objects.create(
                full_name=full_name,
                email=email,
                phone=phone,
                property=prop,
                message=message,
                status=status,
                assigned_agent=agent,
            )
            messages.success(request, f'Inquiry from "{full_name}" added.')
            return redirect('manage_inquiries')

    inquiries = Inquiry.objects.select_related('property', 'assigned_agent').all()
    properties = Property.objects.all()
    agents = User.objects.filter(
        Q(is_superuser=True) | Q(is_staff=True) | Q(groups__name__in=['Admin', 'Agent'])
    ).distinct()

    return render(request, 'dashboard/inquiries.html', {
        'inquiries': inquiries,
        'properties': properties,
        'agents': agents,
        'total_inquiries': inquiries.count(),
        'new_count': inquiries.filter(status='New').count(),
        'assigned_count': inquiries.filter(status='Assigned').count(),
        'resolved_count': inquiries.filter(status='Resolved').count(),
        'status_choices': Inquiry.STATUS_CHOICES,
    })


@login_required(login_url='login')
def update_inquiry_status(request, inquiry_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        inquiry = get_object_or_404(Inquiry, pk=inquiry_id)
        new_status = request.POST.get('status')
        if new_status in dict(Inquiry.STATUS_CHOICES):
            inquiry.status = new_status
            inquiry.save()
            messages.success(request, f'Inquiry from "{inquiry.full_name}" marked as {new_status}.')
    return redirect('manage_inquiries')


@login_required(login_url='login')
def delete_inquiry(request, inquiry_id):
    if not is_admin_user(request.user):
        messages.error(request, 'Admin access is required.')
        return redirect('agent_dashboard')

    if request.method == 'POST':
        inquiry = get_object_or_404(Inquiry, pk=inquiry_id)
        name = inquiry.full_name
        inquiry.delete()
        messages.success(request, f'Inquiry from "{name}" deleted.')
    return redirect('manage_inquiries')
