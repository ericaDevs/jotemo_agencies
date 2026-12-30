from django.db import migrations, models
from django.utils.text import slugify


def populate_slugs(apps, schema_editor):
    Property = apps.get_model('Properties', 'Property')
    used = set()
    for prop in Property.objects.all():
        base = slugify(prop.title) or 'property'
        slug = base
        counter = 1
        while slug in used:
            slug = f'{base}-{counter}'
            counter += 1
        prop.slug = slug
        prop.save(update_fields=['slug'])
        used.add(slug)


class Migration(migrations.Migration):

    dependencies = [
        ('Properties', '0004_propertyimage'),
    ]

    operations = [
        migrations.AddField(
            model_name='property',
            name='slug',
            field=models.SlugField(blank=True, default='', max_length=180),
        ),
        migrations.RunPython(populate_slugs, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='property',
            name='slug',
            field=models.SlugField(blank=True, max_length=180, unique=True),
        ),
    ]
