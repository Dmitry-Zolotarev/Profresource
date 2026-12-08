import django
import os
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()

from django.db.models import Count
from main.models import Слушатели

duplicates = Слушатели.objects.exclude(Номер_СНИЛС__isnull=True).exclude(Номер_СНИЛС='').values('Номер_СНИЛС').annotate(cnt=Count('id')).filter(cnt__gt=1)

if duplicates:
    print("Found duplicate SNILS:")
    for d in duplicates:
        print(f"  {d['Номер_СНИЛС']}: {d['cnt']} times")
else:
    print("No duplicate SNILS found.")
