import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()

from django.urls import reverse

print('diploma_list:', reverse('diploma_list'))
print('delete_diploma:', reverse('delete_diploma', kwargs={'id': 1}))
