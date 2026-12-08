import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()

from main.models import Улицы, Населенные_пункты

# Проверка нарушенных связей
invalid_streets = Улицы.objects.filter(Населенный_пункт__isnull=False).exclude(
    Населенный_пункт__в_базе_данных=True
)

# Простой способ - получить все существующие ID существующих населенных пунктов
existing_np_ids = set(Населенные_пункты.objects.values_list('id', flat=True))
invalid_count = Улицы.objects.filter(
    Населенный_пункт__isnull=False
).exclude(
    Населенный_пункт_id__in=existing_np_ids
).count()

print(f"Invalid street-np links: {invalid_count}")

# Показать примеры
examples = Улицы.objects.filter(
    Населенный_пункт__isnull=False
).exclude(
    Населенный_пункт_id__in=existing_np_ids
)[:5]

for ex in examples:
    print(f"  Street ID {ex.id}: Населенный_пункт_id = {ex.Населенный_пункт_id}")
