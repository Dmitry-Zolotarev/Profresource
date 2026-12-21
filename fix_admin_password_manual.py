"""
Скрипт для исправления пароля пользователя admin.
Запустить: python fix_admin_password_manual.py
Пароль: s0dfh652c9f1
"""
import os
import sys

# Добавляем проект в путь
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'WebApp.settings')

import django
django.setup()

from django.contrib.auth.models import User
from django.contrib.auth.hashers import make_password, check_password


def fix_password():
    """Исправляет пароль пользователя admin на s0dfh652c9f1"""
    PASSWORD = 's0dfh652c9f1'
    USERNAME = 'admin'
    
    try:
        user = User.objects.get(username=USERNAME)
    except User.DoesNotExist:
        print(f"ОШИБКА: Пользователь '{USERNAME}' не найден в базе данных")
        return False
    
    old_hash = user.password
    print(f"Текущий хеш (длина {len(old_hash)}):")
    print(f"{old_hash[:80]}...")
    print()
    
    # Генерируем правильный PBKDF2 хеш
    new_hash = make_password(PASSWORD)
    print(f"Новый хеш (длина {len(new_hash)}):")
    print(f"{new_hash}")
    print()
    
    # Сохраняем в базу
    user.password = new_hash
    user.save(update_fields=['password'])
    print("✓ Пароль сохранён в базе данных")
    print()
    
    # Проверяем
    is_valid = check_password(PASSWORD, user.password)
    if is_valid:
        print("✓✓✓ УСПЕХ! Пароль успешно верифицируется")
        print(f"   Логин: {USERNAME}")
        print(f"   Пароль: {PASSWORD}")
    else:
        print("✗ ОШИБКА: Проверка пароля не пройдена")
    
    return is_valid


if __name__ == '__main__':
    print("=" * 60)
    print("ИСПРАВЛЕНИЕ ПАРОЛЯ ADMIN")
    print("=" * 60)
    print()
    fix_password()
    print()
    print("=" * 60)
