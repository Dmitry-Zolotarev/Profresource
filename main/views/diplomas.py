"""
Views для управления дипломами слушателей.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse
from django.db.utils import IntegrityError
import json

from ..models import Слушатели, Дипломы_слушателей


def дипломы_слушателей_view(request):
    """Управление дипломами слушателей."""
    if request.method == "POST":
        try:
            слушатель_id = request.POST.get('Слушатель_id')
            тип_образования = request.POST.get('Тип_образования')
            серия_диплома = request.POST.get('Серия_диплома', '')
            номер_диплома = request.POST.get('Номер_диплома', '')
            образовательная_организация = request.POST.get('Образовательная_организация', '')
            год_окончания = request.POST.get('Год_окончания')

            if not слушатель_id or not тип_образования:
                messages.error(request, "Пожалуйста, заполните все обязательные поля!")
                return redirect('diploma_list')

            слушатель = get_object_or_404(Слушатели, id=слушатель_id)

            # Проверяем, есть ли уже диплом у этого слушателя
            if Дипломы_слушателей.objects.filter(Слушатель=слушатель).exists():
                messages.warning(request, "У этого слушателя уже есть запись о дипломе!")
            else:
                год_val = int(год_окончания) if год_окончания else None
                Дипломы_слушателей.objects.create(
                    Слушатель=слушатель,
                    Тип_образования=тип_образования,
                    Серия_диплома=серия_диплома,
                    Номер_диплома=номер_диплома,
                    Образовательная_организация=образовательная_организация,
                    Год_окончания=год_val
                )
                messages.success(request, "Диплом успешно добавлен!")
            
            return redirect('diploma_list')
        except IntegrityError:
            messages.error(request, "Для этого человека уже есть запись о дипломе!")
        except Exception as e:
            messages.error(request, f"Ошибка при добавлении диплома: {str(e)}")
            return redirect('diploma_list')

    дипломы = Дипломы_слушателей.objects.select_related(
        'Слушатель',
    )
    
    слушатели_data = list(
        Слушатели.objects.all().values('id', 'Фамилия', 'Имя', 'Отчество', 'ИНН', 'Дата_рождения')
    )
    # Конвертируем даты в строки для JSON
    for item in слушатели_data:
        if item.get('Дата_рождения'):
            item['Дата_рождения'] = item['Дата_рождения'].strftime('%Y-%m-%d')
    
    return render(request, 'main/DiplomaList.html', {
        'дипломы': дипломы,
        'слушатели_json': json.dumps(слушатели_data, ensure_ascii=False),
        'слушатели': Слушатели.objects.all()
    })


def delete_diploma(request, id):
    """Удаление записи о дипломе."""
    obj = get_object_or_404(Дипломы_слушателей, id=id)
    obj.delete()
    messages.success(request, "Запись о дипломе удалена.")
    return redirect('diploma_list')
