"""
Views для управления дипломами слушателей.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.utils import IntegrityError
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from io import BytesIO
import json

from ..models import Слушатели, Дипломы_слушателей
from ..decorators import require_role, require_admin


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


@require_role('admin')
def delete_diploma(request, id):
    """Удаление записи о дипломе."""
    obj = get_object_or_404(Дипломы_слушателей, id=id)
    obj.delete()
    messages.success(request, "Запись о дипломе удалена.")
    return redirect('diploma_list')


@require_role('admin')
def export_diplomas_XLSX(request):
    """Экспорт данных об образовании в Excel."""
    try:
        wb = Workbook()
        ws = wb.active
        ws.append(["Слушатель", "ИНН", "Тип образования", "Серия диплома", "Номер диплома", "Учебное заведение", "Год окончания"])
        
        for диплом in Дипломы_слушателей.objects.select_related('Слушатель'):
            тип = {'высшее': 'Высшее', 'среднее_проф': 'Среднее профессиональное'}.get(диплом.Тип_образования, диплом.Тип_образования)
            ws.append([
                f"{диплом.Слушатель.Фамилия} {диплом.Слушатель.Имя} {диплом.Слушатель.Отчество or ''}",
                диплом.Слушатель.ИНН or "-",
                тип,
                диплом.Серия_диплома or "-",
                диплом.Номер_диплома or "-",
                диплом.Образовательная_организация or "-",
                диплом.Год_окончания or "-"
            ])
        
        for col in ws.columns:
            max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = max_length + 2
        
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="Дипломы.xlsx"'
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response.write(output.read())
        return response
    except Exception as e:
        return JsonResponse({"error": f"Ошибка при генерации Excel: {str(e)}"}, status=500)
