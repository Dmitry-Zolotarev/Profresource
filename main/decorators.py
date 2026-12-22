"""
Декораторы для проверки роли пользователя.
"""

from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages


def require_role(*roles):
    """
    Декоратор для проверки роли пользователя.
    usage: @require_role('admin', 'methodist')
    """
    def decorator(view_func):
        @wraps(view_func)
        def wrapper(request, *args, **kwargs):
            if not request.user.is_authenticated:
                messages.warning(request, 'Необходимо авторизоваться.')
                return redirect('login')
            
            profile = getattr(request.user, 'profile', None)
            if not profile or profile.role not in roles:
                messages.error(request, 'У вас нет доступа к этой странице.')
                return redirect('edit_profile') if profile else redirect('student_list')
            
            return view_func(request, *args, **kwargs)
        return wrapper
    return decorator


def require_admin(view_func):
    """Только администратор."""
    @wraps(view_func)
    @require_role('admin')
    def wrapper(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return wrapper


def require_methodist_or_admin(view_func):
    """Методист или администратор."""
    @wraps(view_func)
    @require_role('admin', 'methodist')
    def wrapper(request, *args, **kwargs):
        return view_func(request, *args, **kwargs)
    return wrapper
