"""
Команда для создания первого администратора.
Использование: python manage.py createfirstadmin
"""

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from main.models import Профиль_пользователя


class Command(BaseCommand):
    help = 'Создаёт первого администратора с логином admin и паролем admin123'
    
    def handle(self, *args, **options):
        # Проверяем, есть ли уже администраторы
        admin_count = Профиль_пользователя.objects.filter(role='admin').count()
        if admin_count > 0:
            self.stdout.write(self.style.WARNING('Администраторы уже существуют. Команда пропущена.'))
            return
        
        # Создаём суперпользователя
        if User.objects.filter(username='admin').exists():
            self.stdout.write(self.style.ERROR('Пользователь "admin" уже существует.'))
            return
        
        user = User.objects.create_superuser(
            username='admin',
            email='admin@profresource.local',
            password='ProfResource@2026',
            first_name='Администратор',
            last_name='Системы',
        )
        
        Профиль_пользователя.objects.create(
            user=user,
            role='admin',
            status='approved',
        )
        
        self.stdout.write(self.style.SUCCESS(
            'Администратор создан успешно!\n'
            'Логин: admin\n'
            'Пароль: ProfResource@2026'
        ))
