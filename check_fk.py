import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()

from main.models import Улицы

# Получить все существующие ID
existing_np_ids = set()
try:
    from main.models import Населенные_пункты
    existing_np_ids = set(Населенные_пункты.objects.values_list('id', flat=True))
    print(f"Existing NP IDs count: {len(existing_np_ids)}")
except:
    print("Cannot query Населенные_пункты")

# Найти нарушенные связи
invalid = Улицы.objects.filter(Населенный_пункт__isnull=False).exclude(Населенный_пункт_id__in=existing_np_ids)
print(f"Invalid links: {invalid.count()}")

if invalid.exists():
    print("Examples:")
    for u in invalid[:10]:
        print(f"  ID={u.id}, Населенный_пункт_id={u.Населенный_пункт_id}")
