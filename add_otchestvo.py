import os
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')

import django
django.setup()

from django.db import connection

with connection.cursor() as cursor:
    # Проверяем, существует ли колонка
    cursor.execute("PRAGMA table_info(main_профиль_пользователя)")
    columns = [row[1] for row in cursor.fetchall()]
    
    if 'Отчество' not in columns:
        cursor.execute("ALTER TABLE main_профиль_пользователя ADD COLUMN Отчество VARCHAR(100) NOT NULL DEFAULT ''")
        print("Column 'Отчество' added successfully")
    else:
        print("Column 'Отчество' already exists")
