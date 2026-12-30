from django.shortcuts import render
from .models import Property


def properties(request):
    listings = Property.objects.prefetch_related('images').all()
    return render(request, 'properties.html', {
        'properties': listings,
    })
