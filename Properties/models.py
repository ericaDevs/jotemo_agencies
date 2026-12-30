from django.db import models


class Property(models.Model):
    PROPERTY_TYPES = [
        ('House', 'House & Villa'),
        ('Apartment', 'Apartment'),
        ('Plot', 'Plot & Land'),
        ('Commercial', 'Commercial'),
    ]
    LISTING_TYPES = [
        ('Sale', 'For Sale'),
        ('Rent', 'For Rent'),
    ]
    STATUS_CHOICES = [
        ('Available', 'Available'),
        ('Occupied', 'Occupied'),
        ('Reserved', 'Reserved'),
        ('Sold', 'Sold'),
    ]
    LOCATIONS = [
        ('Milimani', 'Milimani'),
        ('Lakeview', 'Lakeview'),
        ('Kayole', 'Kayole'),
        ('Karagita', 'Karagita'),
        ('Kinungi', 'Kinungi'),
        ('Naivasha Town', 'Naivasha Town'),
    ]

    title = models.CharField(max_length=150)
    location = models.CharField(max_length=100, choices=LOCATIONS, default='Milimani')
    property_type = models.CharField(max_length=30, choices=PROPERTY_TYPES, default='House')
    listing_type = models.CharField(max_length=10, choices=LISTING_TYPES, default='Rent')
    price = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Available')
    bedrooms = models.PositiveIntegerField(default=0)
    bathrooms = models.PositiveIntegerField(default=0)
    size_label = models.CharField(max_length=50, blank=True)
    assigned_caretaker = models.CharField(max_length = 150, blank = False)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Properties'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.title} ({self.location})'


class PropertyImage(models.Model):
    property = models.ForeignKey(
        Property,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image = models.ImageField(upload_to='properties/')
    uploaded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'properties_images'
        ordering = ['uploaded_at']

    def __str__(self):
        return f'Image for {self.property.title}'
