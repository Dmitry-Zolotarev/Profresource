import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()
from main.models import Организации, Человек_организация

for org in Организации.objects.all():
    count = Человек_организация.objects.filter(Организация=org).count()
    print(f"Организация: {org.Название} (id={org.id}) — сотрудников: {count}")
