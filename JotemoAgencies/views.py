from django.shortcuts import render
from Properties.models import Property


def home(request):
    featured_properties = Property.objects.prefetch_related('images').all()[:5]
    return render(request, 'home.html', {
        'featured_properties': featured_properties,
    })


def about(request):
    return render(request, 'about.html')


def services(request):
    return render(request, 'services.html')
