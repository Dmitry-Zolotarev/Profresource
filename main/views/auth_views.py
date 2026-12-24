"""
Views для аутентификации и управления пользователями.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, update_session_auth_hash
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import User
from django.contrib import messages
from django.core.paginator import Paginator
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
            login(request, user)
            return redirect('student_list')
        else:
            messages.error(request, 'Неверное имя пользователя или пароль.')
    
    return render(request, 'main/login.html')


def logout_view(request):
    """Выход из системы."""
    logout(request)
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
    
    # Пагинация - 20 пользователей на странице
    paginator = Paginator(users, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    return render(request, 'main/admin_users.html', {'page_obj': page_obj})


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
        otchestvo = request.POST.get('otchestvo', '')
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
            Отчество=otchestvo,
        )
        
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
        return redirect('admin_users')
    
    return redirect('admin_users')


def edit_profile_view(request):
    """Редактирование профиля и смена пароля."""
    if not request.user.is_authenticated:
        return redirect('login')
    
    if request.method == 'POST':
        action = request.POST.get('action', '')
        
        # Получаем свежую копию пользователя из БД
        user = User.objects.get(id=request.user.id)
        
        if action == 'change_password':
            # Только смена пароля
            old_password = request.POST.get('old_password', '')
            new_password = request.POST.get('new_password', '')
            
            if not old_password:
                messages.error(request, 'Для смены пароля введите текущий пароль.')
            elif not check_password(old_password, user.password):
                messages.error(request, 'Введён неверный пароль.')
            elif len(new_password) < 6:
                messages.error(request, 'Пароль должен содержать минимум 6 символов.')
            else:
                user.set_password(new_password)
                user.save(update_fields=['password'])
                update_session_auth_hash(request, user)
                messages.success(request, 'Пароль успешно изменён!')
        else:
            # Обновление личных данных (или профиль + пароль)
            first_name = request.POST.get('first_name', '')
            last_name = request.POST.get('last_name', '')
            otchestvo = request.POST.get('otchestvo', '')
            
            user.first_name = first_name
            user.last_name = last_name
            user.save(update_fields=['first_name', 'last_name'])
            
            # Сохраняем отчество в профиле
            try:
                profile = user.profile
            except Профиль_пользователя.DoesNotExist:
                profile = Профиль_пользователя.objects.create(user=user, role='methodist', status='approved')
            profile.Отчество = otchestvo
            profile.save(update_fields=['Отчество'])
            
            # Если есть смена пароля вместе с профилем
            old_password = request.POST.get('old_password', '')
            new_password = request.POST.get('new_password', '')
            
            if new_password or old_password:
                if not old_password:
                    messages.error(request, 'Для смены пароля введите текущий пароль.')
                elif not check_password(old_password, user.password):
                    messages.error(request, 'Введён неверный пароль.')
                elif len(new_password) < 6:
                    messages.error(request, 'Пароль должен содержать минимум 6 символов.')
                else:
                    user.set_password(new_password)
                    user.save(update_fields=['password'])
                    update_session_auth_hash(request, user)
                    messages.success(request, 'Пароль успешно изменён!')
                return redirect('edit_profile')

            messages.success(request, 'Профиль успешно обновлён!')
        return redirect('edit_profile')
    
    # Загружаем отчество из профиля пользователя
    try:
        user_profile = request.user.profile
    except Профиль_пользователя.DoesNotExist:
        user_profile = None
    
    return render(request, 'main/edit_profile.html', {'user_profile': user_profile})
