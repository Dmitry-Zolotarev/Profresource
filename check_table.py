import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')
django.setup()

from django.db import connection

# Проверить структуру таблицы
with connection.cursor() as cursor:
    cursor.execute("PRAGMA table_info(main_дипломы_слушателей)")
    columns = cursor.fetchall()
    print("Table columns:")
    for col in columns:
        print(f"  {col}")
