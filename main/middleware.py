"""
Middleware для проверки авторизации и роли пользователя.
"""

from django.shortcuts import redirect
from django.conf import settings


# Страницы, доступные без авторизации
PUBLIC_URLS = [
    '/login/',
    '/register/',
    '/admin/',
]

# Страницы, доступные только неавторизованным (перенаправляют на student_list)
LOGIN_ONLY_URLS = [
    '/login/',
    '/register/',
]


class RoleMiddleware:
    """
    Middleware, которое:
    1. Проверяет авторизацию для защищённых страниц
    2. Перенаправляет авторизованных пользователей с login/register на student_list
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        path = request.path_info
        
        # Если пользователь авторизован и пытается зайти на login/register — редирект
        if request.user.is_authenticated and path in LOGIN_ONLY_URLS:
            return redirect(settings.LOGIN_REDIRECT_URL)
        
        # Если пользователь не авторизован и пытается зайти на защищённую страницу
        if not request.user.is_authenticated and not any(path.startswith(url) for url in PUBLIC_URLS):
            return redirect(settings.LOGIN_URL)
        
        response = self.get_response(request)
        return response
