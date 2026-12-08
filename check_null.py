import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()

from main.models import Населенные_пункты
null_count = Населенные_пункты.objects.filter(Регион__isnull=True).count()
print(f'NULL count: {null_count}')
