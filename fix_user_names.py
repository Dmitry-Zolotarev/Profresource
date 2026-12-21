import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')

import django
django.setup()

from django.contrib.auth.models import User

user = User.objects.get(username='admin')
user.first_name = 'Администратор'
user.last_name = ''
user.save()
print(f"Updated: first_name='{user.first_name}', last_name='{user.last_name}'")
print(f"Full name: {user.get_full_name()}")
