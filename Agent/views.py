from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render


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


def login_view(request):
    if request.user.is_authenticated:
        if is_admin_user(request.user):
            return redirect('admin_dashboard')
        if is_agent_user(request.user):
            return redirect('agent_dashboard')

    if request.method == 'POST':
        identifier = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        # Allow login with username directly
        user = authenticate(request, username=identifier, password=password)

        # Fallback: allow login with email if no username match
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
                login(request, user)
                return redirect('admin_dashboard')
            elif is_agent_user(user):
                login(request, user)
                return redirect('agent_dashboard')
            else:
                messages.error(request, 'Your account does not have an Admin or Agent role assigned.')
                return render(request, 'auth/login.html')
        else:
            messages.error(request, 'Invalid username/email or password.')

    return render(request, 'auth/login.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been signed out.')
    return redirect('login')


@login_required(login_url='login')
def agent_dashboard(request):
    if not (is_agent_user(request.user) or is_admin_user(request.user)):
        messages.error(request, 'You do not have permission to access the Agent dashboard.')
        return redirect('login')
    return render(request, 'agent/overview.html')
