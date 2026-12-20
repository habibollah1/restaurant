from django.db import migrations, models
from django.utils.text import slugify


def fill_empty_category_slugs(apps, schema_editor):
    Category = apps.get_model('menu', 'Category')
    used = set(
        Category.objects.exclude(slug='').values_list('slug', flat=True)
    )

    for category in Category.objects.filter(slug='').order_by('id'):
        base = slugify(category.name, allow_unicode=True) or f'category-{category.pk}'
        slug = base[:100]
        suffix = 2
        while slug in used:
            suffix_text = f'-{suffix}'
            slug = f'{base[:100 - len(suffix_text)]}{suffix_text}'
            suffix += 1
        category.slug = slug
        category.save(update_fields=['slug'])
        used.add(slug)


def noop_reverse(apps, schema_editor):
    # Keep repaired slugs; reversing must not clear or delete category data.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('menu', '0016_couponusage_status_and_consumed_at'),
    ]

    operations = [
        migrations.AlterField(
            model_name='category',
            name='slug',
            field=models.SlugField(allow_unicode=True, blank=True, max_length=100, unique=True),
        ),
        migrations.RunPython(fill_empty_category_slugs, noop_reverse),
    ]
