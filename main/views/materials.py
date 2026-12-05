"""
Views для управления материалами.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from ..models import Материалы_курсов, Курсы, Типы_материалов


def материалы_view(request):
    """Управление материалами."""
    if request.method == 'POST':
        if Материалы_курсов.objects.filter(
                Название=request.POST.get('Название'),
                Ссылка_на_материал=request.POST.get('Ссылка'),
                Курс_id=request.POST.get('Курс'),
                Тип_id=request.POST.get('Тип'),
            ).exists():
            messages.warning(request, "Такой материал уже есть в базе данных!")
        else:
            Материалы_курсов.objects.create(
                Название=request.POST.get('Название'),
                Ссылка_на_материал=request.POST.get('Ссылка'),
                Курс_id=request.POST.get('Курс'),
                Тип_id=request.POST.get('Тип'),
            )
            return redirect('material_list')
    return render(request, 'main/MaterialList.html', {
        'материалы': Материалы_курсов.objects.all(),
        'курсы': Курсы.objects.all(),
        'типы': Типы_материалов.objects.all(),
    })


def delete_material(request, id):
    get_object_or_404(Материалы_курсов, id=id).delete()
    return redirect('material_list')
