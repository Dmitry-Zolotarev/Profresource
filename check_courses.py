import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()
from main.models import Курсы
print(list(Курсы.objects.values('id', 'Название', 'Объём_часов')))
