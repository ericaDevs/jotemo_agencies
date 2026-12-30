from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import Group, User
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from Agent.views import is_admin_user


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

    admin_count = User.objects.filter(
        Q(is_superuser=True) | Q(is_staff=True) | Q(groups__name='Admin')
    ).distinct().count()
    agent_count = User.objects.filter(groups__name='Agent').distinct().count()

    return render(request, 'dashboard/overview.html', {
        'admin_count': admin_count,
        'agent_count': agent_count,
    })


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

    return render(request, 'dashboard/users.html', {
        'users_with_roles': users_with_roles,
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
