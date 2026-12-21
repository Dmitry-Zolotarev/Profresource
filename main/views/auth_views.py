"""
Views для аутентификации и управления пользователями.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.contrib import messages
from django.db import IntegrityError

from ..models import Профиль_пользователя, Слушатели, Группы


def custom_authenticate(username, password):
    """
    Кастомная проверка пароля с автоматическим исправлением повреждённого хеша.
    Использует Django's PBKDF2-SHA256 для верификации.
    """
    try:
        user = User.objects.get(username=username)
        # check_password обрабатывает все форматы хешей PBKDF2
        if check_password(password, user.password):
            # Если пароль прошёл проверку, обновляем хеш на правильный
            # (на случай если в БД повреждённый/старый формат)
            if not user.password.startswith('pbkdf2_sha256$'):
                user.password = make_password(password)
                user.save(update_fields=['password'])
            return user
        return None
    except User.DoesNotExist:
        return None


def login_view(request):
    """Страница входа в систему."""
    if request.user.is_authenticated:
        return redirect('student_list')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = custom_authenticate(username, password)
        if user is not None:
            profile = getattr(user, 'profile', None)
            if profile and not profile.is_approved:
                messages.warning(request, 'Ваш аккаунт ожидает подтверждения.')
                return redirect('login')
            
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.get_full_name() or username}!')
            return redirect('student_list')
        else:
            messages.error(request, 'Неверное имя пользователя или пароль.')
    
    return render(request, 'main/login.html')


def logout_view(request):
    """Выход из системы."""
    logout(request)
    messages.info(request, 'Вы вышли из системы.')
    return redirect('login')


def register_view(request):
    """Регистрация отключена - только администратор может создавать пользователей."""
    return redirect('login')


def register_methodist_view(request):
    """Регистрация методиста (только для админа)."""
    if not request.user.is_authenticated or not request.user.is_superuser:
        messages.error(request, 'Доступ запрещён.')
        return redirect('login')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Пользователь с таким именем уже существует.')
            return redirect('register_methodist')
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        
        Профиль_пользователя.objects.create(
            user=user,
            role='methodist',
            status='approved',
        )
        
        messages.success(request, f'Методист {user.get_full_name() or username} создан.')
        return redirect('student_list')
    
    return render(request, 'main/register_methodist.html')


def admin_users_view(request):
    """Панель управления пользователями (только для админа)."""
    if not request.user.is_authenticated or not request.user.is_superuser:
        messages.error(request, 'Доступ запрещён.')
        return redirect('login')
    
    users = User.objects.all().select_related('profile')
    return render(request, 'main/admin_users.html', {'users': users})


def create_user_view(request):
    """Создание пользователя (только для админа)."""
    if not request.user.is_authenticated or not request.user.is_superuser:
        return redirect('login')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        email = request.POST.get('email', '')
        first_name = request.POST.get('first_name', '')
        last_name = request.POST.get('last_name', '')
        role = request.POST.get('role')
        
        if not username or not password:
            messages.error(request, 'Username и пароль обязательны.')
            return redirect('admin_users')
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Пользователь уже существует.')
            return redirect('admin_users')
        
        user = User.objects.create_user(
            username=username,
            password=password,
            email=email,
            first_name=first_name,
            last_name=last_name,
        )
        
        Профиль_пользователя.objects.create(
            user=user,
            role=role,
            status='approved',
        )
        
        messages.success(request, f'Пользователь {username} создан.')
        return redirect('admin_users')
    
    return redirect('admin_users')


def delete_user_view(request, id):
    """Удаление пользователя (только для админа)."""
    if not request.user.is_authenticated or not request.user.is_superuser:
        return redirect('login')
    
    if request.method == 'POST':
        user = get_object_or_404(User, id=id)
        
        # Нельзя удалить себя
        if user == request.user:
            messages.error(request, 'Нельзя удалить свой аккаунт.')
            return redirect('admin_users')
        
        username = user.username
        user.delete()
        
        messages.success(request, f'Пользователь {username} удалён.')
        return redirect('admin_users')
    
    return redirect('admin_users')
