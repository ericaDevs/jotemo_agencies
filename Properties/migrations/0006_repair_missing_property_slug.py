from django.db import migrations, models
from django.utils.text import slugify


def repair_missing_slug_column(apps, schema_editor):
    Property = apps.get_model('Properties', 'Property')
    db_alias = schema_editor.connection.alias

    with schema_editor.connection.cursor() as cursor:
        columns = {
            column.name
            for column in schema_editor.connection.introspection.get_table_description(
                cursor,
                Property._meta.db_table,
            )
        }

    if 'slug' in columns:
        return

    temporary_slug_field = models.SlugField(
        blank=True,
        db_index=False,
        max_length=180,
        null=True,
    )
    temporary_slug_field.set_attributes_from_name('slug')
    temporary_slug_field.model = Property
    schema_editor.add_field(Property, temporary_slug_field)

    used_slugs = set()
    properties = (
        Property.objects.using(db_alias)
        .only('pk', 'title')
        .order_by('pk')
    )
    for prop in properties.iterator():
        base_slug = (slugify(prop.title) or 'property')[:180].strip('-') or 'property'
        slug = base_slug
        counter = 1
        while slug in used_slugs:
            suffix = f'-{counter}'
            slug = f'{base_slug[:180 - len(suffix)].rstrip("-")}{suffix}'
            counter += 1

        Property.objects.using(db_alias).filter(pk=prop.pk).update(slug=slug)
        used_slugs.add(slug)

    schema_editor.alter_field(
        Property,
        temporary_slug_field,
        Property._meta.get_field('slug'),
        strict=True,
    )


class Migration(migrations.Migration):

    dependencies = [
        ('Properties', '0005_property_slug'),
    ]

    operations = [
        migrations.RunPython(
            repair_missing_slug_column,
            migrations.RunPython.noop,
        ),
    ]
