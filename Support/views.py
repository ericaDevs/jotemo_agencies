import re

from django.contrib import messages
from django.http import JsonResponse
from django.shortcuts import redirect, render

from Agent.views import is_admin_user
from .models import Inquiry


EMAIL_RE = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def contacts(request):
    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        message_text = request.POST.get('message', '').strip()

        errors = []
        if not full_name:
            errors.append('Full name is required.')
        if not message_text:
            errors.append('Message is required.')
        if email and not EMAIL_RE.match(email):
            errors.append('Please enter a valid email address.')
        if not email and not phone:
            errors.append('Please provide at least an email address or phone number.')

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'contacts.html', {
                'form_data': {
                    'full_name': full_name,
                    'email': email,
                    'phone': phone,
                    'message': message_text,
                }
            })

        Inquiry.objects.create(
            full_name=full_name,
            email=email,
            phone=phone,
            message=message_text,
            status='New',
        )
        messages.success(request, 'Thank you! Your inquiry has been sent. Our team will contact you shortly.')
        return redirect('contacts')

    return render(request, 'contacts.html')


def inquiries_api(request):
    if not request.user.is_authenticated or not is_admin_user(request.user):
        return JsonResponse({'error': 'Unauthorized'}, status=403)

    inquiries_qs = Inquiry.objects.select_related('property', 'assigned_agent').all()
    data = [
        {
            'id': inq.id,
            'full_name': inq.full_name,
            'email': inq.email,
            'phone': inq.phone,
            'property': inq.property.title if inq.property else None,
            'message': inq.message,
            'status': inq.status,
            'created_at': inq.created_at.strftime('%Y-%m-%d %H:%M'),
        }
        for inq in inquiries_qs
    ]

    return JsonResponse({
        'inquiries': data,
        'metrics': {
            'total': inquiries_qs.count(),
            'new': inquiries_qs.filter(status='New').count(),
            'assigned': inquiries_qs.filter(status='Assigned').count(),
            'resolved': inquiries_qs.filter(status='Resolved').count(),
        },
    })
