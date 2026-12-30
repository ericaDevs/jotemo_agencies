from django.shortcuts import get_object_or_404, render
from .models import Property


def properties(request):
    listings = Property.objects.prefetch_related('images').all()
    return render(request, 'properties.html', {
        'properties': listings,
    })


def property_detail(request, slug):
    prop = get_object_or_404(Property.objects.prefetch_related('images'), slug=slug)
    return render(request, 'property_detail.html', {
        'property': prop,
        'images': prop.images.all(),
    })
