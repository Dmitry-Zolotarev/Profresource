"""
Context processor для добавления информации о роли пользователя в шаблоны.
"""

from main.models import Профиль_пользователя


def role_context(request):
    """Добавляет информацию о роли пользователя в контекст каждого шаблона."""
    if request.user.is_authenticated:
        try:
            profile = request.user.profile
        except Профиль_пользователя.DoesNotExist:
            profile = None
        return {
            'user_role': profile.role if profile else None,
            'is_admin': profile.is_admin if profile else False,
            'is_methodist': profile.is_methodist if profile else False,
            'user_profile': profile,
        }
    return {
        'user_role': None,
        'is_admin': False,
        'is_methodist': False,
        'user_profile': None,
    }
