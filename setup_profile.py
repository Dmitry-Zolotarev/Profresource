import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')

import django
django.setup()

from django.db import connection

# Создаём таблицу Профиль_пользователя напрямую
with connection.cursor() as cursor:
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS main_профиль_пользователя (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
            role VARCHAR(20) NOT NULL,
            status VARCHAR(20) NOT NULL,
            group_id INTEGER,
            CONSTRAINT fk_profile_user FOREIGN KEY (user_id) REFERENCES auth_user(id),
            CONSTRAINT fk_profile_group FOREIGN KEY (group_id) REFERENCES main_группы(id)
        )
    """)
    print("Table main_профиль_пользователя created")

# Создаём пользователя admin с правильным паролем и профилем
from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password

user, created = User.objects.get_or_create(username='admin')
if created:
    user.set_password('s0dfh652c9f1')
    user.save()
    print("User admin created")
else:
    user.password = make_password('s0dfh652c9f1')
    user.save()
    print("Password admin updated")

# Создаём профиль
from main.models import Профиль_пользователя
profile, created = Профиль_пользователя.objects.get_or_create(user=user)
if created:
    profile.role = 'admin'
    profile.status = 'approved'
    profile.save()
    print("Admin profile created")
else:
    profile.role = 'admin'
    profile.status = 'approved'
    profile.save()
    print("Admin profile updated")

print("\nDone! Now you can login:")
print("  Login: admin")
print("  Password: s0dfh652c9f1")
