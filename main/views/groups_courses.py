"""
Views для управления группами и курсами.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from io import BytesIO
import json

from ..models import Группы, Курсы, Типы_курсов, Слушатели, Человек_группа, Статусы, Месяцы, Материалы_курсов
from ..forms import ГруппаForm


def группы_view(request):
    """Управление группами."""
    if request.method == 'POST':
        if 'submit_группа' in request.POST:
            форма = ГруппаForm(request.POST)
            if форма.is_valid():
                if Группы.objects.filter(Курс_id=request.POST.get('Курс')).exists():
                    messages.warning(request, "Такая группа уже существует для этого курса!")
                else:
                    форма.save()
                    messages.success(request, "Группа успешно добавлена!")
                    return redirect('group_list')
        elif 'submit_привязка' in request.POST:
            if Человек_группа.objects.filter(
                Слушатель_id=request.POST.get('Слушатель'),
                Группа_id=request.POST.get('Группа'),
            ).exists():
                messages.warning(request, "Эта привязка уже есть в базе данных!")
            else:
                Человек_группа.objects.create(
                    Слушатель_id=request.POST.get('Слушатель'),
                    Группа_id=request.POST.get('Группа'),
                    Статус_id=1,
                )
                messages.success(request, "Слушатель привязан к группе!")
                return redirect('group_list')
    
    return render(request, 'main/GroupList.html', {
        'курсы': Курсы.objects.all(),
        'слушатели': Слушатели.objects.all(),
        'группы': Группы.objects.all(),
        'Человек_группа': Человек_группа.objects.all(),
        'статусы': Статусы.objects.all(),
        'форма_группы': ГруппаForm(),
    })


def курсы_view(request):
    """Управление курсами."""
    if request.method == 'POST':
        if Курсы.objects.filter(
                Тип_id=request.POST.get('Тип'),
                Название=request.POST.get('Название'),
        ).exists():
            messages.warning(request, "Такой курс уже есть в базе данных!")
        else:
            Курсы.objects.create(
                Тип_id=request.POST.get('Тип'),
                Название=request.POST.get('Название'),
                Объём_часов=request.POST.get('Объём_часов'),
            )
            messages.success(request, "Курс успешно добавлен!")
            return redirect('course_list')
    
    return render(request, 'main/CourseList.html', {
        'типы_курсов': Типы_курсов.objects.all(),
        'курсы': Курсы.objects.all(),
    })


def delete_group(request, id):
    группа = get_object_or_404(Группы, id=id)
    if Человек_группа.objects.filter(Группа=группа).exists():
        messages.error(request, "Удаление отменено — есть зависимые записи!")
    else:
        группа.delete()
        messages.success(request, "Группа удалена.")
    return redirect('group_list')


def delete_group_linking(request, id):
    get_object_or_404(Человек_группа, id=id).delete()
    return redirect('group_list')


def delete_course(request, id):
    курс = get_object_or_404(Курсы, id=id)
    if Группы.objects.filter(Курс=курс).exists() \
       or Материалы_курсов.objects.filter(Курс=курс).exists():
        messages.error(request, "Удаление отменено — есть зависимые записи!")
    else:
        курс.delete()
        messages.success(request, "Курс удален.")
    return redirect('course_list')


def export_groups_XLSX(request):
    try:
        wb = Workbook()
        ws = wb.active
        ws.append(["Слушатель", "Статус", "Группа", "Курс", "Тип курса"])
        
        for чел_группа in Человек_группа.objects.all():
            ws.append([
                f"{чел_группа.Слушатель.Фамилия} {чел_группа.Слушатель.Имя} {чел_группа.Слушатель.Отчество or ''} (ИНН: {чел_группа.Слушатель.ИНН})",
                чел_группа.Статус.Название,
                чел_группа.Группа_id,
                чел_группа.Группа.Курс.Название,
                чел_группа.Группа.Курс.Тип.Название,
            ])
        
        for column_cells in ws.columns:
            length = max(len(str(cell.value)) if cell.value else 0 for cell in column_cells)
            column_letter = get_column_letter(column_cells[0].column)
            ws.column_dimensions[column_letter].width = length + 2
        
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="Группы.xlsx"'
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response.write(output.read())
        return response
    except Exception as e:
        return JsonResponse({"error": f"Ошибка: {str(e)}"}, status=500)


def export_courses_XLSX(request):
    try:
        wb = Workbook()
        ws = wb.active
        ws.append(["Название курса", "Тип", "Количество часов"])
        
        for курс in Курсы.objects.all():
            ws.append([
                курс.Название,
                курс.Тип.Название,
                курс.Объём_часов
            ])
        
        for col in ws.columns:
            max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = max_length + 2
        
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="Курсы.xlsx"'
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response.write(output.read())
        return response
    except Exception as e:
        return JsonResponse({"error": f"Ошибка: {str(e)}"}, status=500)
