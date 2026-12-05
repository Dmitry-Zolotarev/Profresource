"""
Views для управления странами.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from ..models import Страны, Слушатели, Регионы


def страны_view(request):
    """Управление странами."""
    if request.method == 'POST':
        if Страны.objects.filter(
                Краткое_название=request.POST.get('Краткое_название'),
                Телефонный_код=request.POST.get('Телефонный_код'),
        ).exists():
            messages.warning(request, "Такой курс уже есть в базе данных!")
        else:
            Страны.objects.create(
                Название=request.POST.get('Название'),
                Краткое_название=request.POST.get('Краткое_название'),
                Телефонный_код=request.POST.get('Телефонный_код'),
            )
            return redirect('country_list')
    return render(request, 'main/CountryList.html', {
        'страны': Страны.objects.all(),
    })


def delete_country(request, id):
    страна = get_object_or_404(Страны, id=id)
    if Слушатели.objects.filter(Гражданство=страна).exists() or Регионы.objects.filter(Страна=страна).exists():
        messages.error(request, "Удаление отменено — есть зависимые записи!")
    else:
        страна.delete()
    return redirect('country_list')
