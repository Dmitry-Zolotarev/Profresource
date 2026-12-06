"""
Views для управления слушателями.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
import json
import re
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.utils import get_column_letter
from io import BytesIO
from datetime import date, datetime
from ..models import (
    Слушатели, Пол, Страны, Человек_группа, Человек_организация,
    Улицы, Почтовые_индексы, Адреса, Адреса_слушателей
)
from ..forms import СлушательForm, СлушательSearchForm
from django.db.utils import IntegrityError



def слушатели_view(request):
    """Список и управление слушателями."""
    search_form = СлушательSearchForm()
    
    if request.method == 'POST':
        if 'search' in request.POST:
            search_form = СлушательSearchForm(request.POST)
            if search_form.is_valid():
                query = search_form.cleaned_data['search']
                слушатели = Слушатели.objects.filter(
                    Q(Фамилия__icontains=query) |
                    Q(Имя__icontains=query) |
                    Q(ИНН__icontains=query) |
                    Q(Номер_СНИЛС__icontains=query)
                )
            else:
                слушатели = Слушатели.objects.all()
        else:
            # Добавление нового слушателя
            форма = СлушательForm(request.POST)
            if форма.is_valid():
                слушатель = форма.save(commit=False)
                
                # Проверка дубликата по ИНН
                инн = форма.cleaned_data.get('ИНН')
                if инн and Слушатели.objects.filter(ИНН=инн).exists():
                    messages.warning(request, "Человек с этим ИНН уже есть в базе данных!")
                else:
                    слушатель.save()
                    messages.success(request, "Слушатель успешно добавлен!")
                    return redirect('student_list')
            else:
                for field, errors in форма.errors.items():
                    for error in errors:
                        messages.error(request, f"Ошибка в поле {field}: {error}")
    else:
        слушатели = Слушатели.objects.all()
    
    russia = Страны.objects.get(Краткое_название='Россия')
    
    return render(request, 'main/ListenerList.html', {
        'слушатели': слушатели,
        'страны': Страны.objects.all(),
        'russia_id': russia.id,
        'полы': Пол.objects.all(),
        'форма': СлушательForm(),
        'search_form': search_form,
    })


def delete_listener(request, id):
    """Удаление слушателя с проверкой зависимостей."""
    слушатель = get_object_or_404(Слушатели, id=id)
    if Человек_группа.objects.filter(Слушатель=слушатель).exists() \
       or Человек_организация.objects.filter(Слушатель=слушатель).exists():
        messages.error(request, "Удаление отменено — есть зависимые записи.")
    else:
        слушатель.delete()
        messages.success(request, "Слушатель удален.")
    return redirect('student_list')


def search_listeners_ajax(request):
    """AJAX поиск слушателей для автозаполнения."""
    query = request.GET.get('q', '')
    
    if len(query) < 2:
        return JsonResponse([], safe=False)
    
    слушатели = Слушатели.objects.filter(
        Q(Фамилия__icontains=query) |
        Q(Имя__icontains=query) |
        Q(ИНН__icontains=query)
    ).values('id', 'Фамилия', 'Имя', 'Отчество', 'ИНН')[:20]
    
    return JsonResponse(list(слушатели), safe=False)


def export_listeners_XLSX(request):
    """Экспорт слушателей в Excel."""
    try:
        wb = Workbook()
        ws = wb.active
        ws.append([
            "Фамилия", "Имя", "Отчество", "Дата рождения", "Пол", "Гражданство",
            "Серия паспорта", "Номер паспорта", "ИНН", "СНИЛС", "Телефон", "Email"
        ])
        
        for слушатель in Слушатели.objects.all():
            ws.append([
                слушатель.Фамилия,
                слушатель.Имя,
                слушатель.Отчество or "",
                слушатель.Дата_рождения.strftime("%d.%m.%Y") if слушатель.Дата_рождения else "",
                слушатель.Пол.Название if слушатель.Пол else "",
                слушатель.Гражданство.Краткое_название if слушатель.Гражданство else "",
                слушатель.Серия_паспорта or "",
                слушатель.Номер_паспорта or "",
                слушатель.ИНН or "",
                слушатель.Номер_СНИЛС or "",
                слушатель.Телефон or "",
                слушатель.Email or ""
            ])
        
        for col in ws.columns:
            max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = max_length + 2
        
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="Слушатели.xlsx"'
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response.write(output.read())
        return response
    except Exception as e:
        return JsonResponse({"error": f"Ошибка при генерации Excel: {str(e)}"}, status=500)


def import_listeners_XLSX(request):
    """Импорт слушателей из Excel."""
    listeners_count = Слушатели.objects.all().count()
    
    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        try:
            wb = openpyxl.load_workbook(excel_file)
            sheet = wb.active
            
            for row in sheet.iter_rows(min_row=2, values_only=True):
                фамилия, имя, отчество, дата_рождения, пол, гражданство, серия, номер_паспорта, инн, снилс, телефон, email = row[:12]
                
                пол_obj = Пол.objects.filter(Название__iexact=пол).first() if пол else None
                гражданство_obj = Страны.objects.filter(Краткое_название__iexact=гражданство).first() if гражданство else None
                
                if isinstance(дата_рождения, str):
                    try:
                        дата_рождения = datetime.strptime(дата_рождения, '%d.%m.%Y').date()
                    except ValueError:
                        continue
                
                if Слушатели.objects.filter(
                    Фамилия=фамилия,
                    Имя=имя,
                    Отчество=отчество,
                    Дата_рождения=дата_рождения,
                    ИНН=инн
                ).exists():
                    continue
                
                if фамилия and имя and дата_рождения and пол_obj and гражданство_obj and номер_паспорта and инн:
                    Слушатели.objects.create(
                        Фамилия=фамилия,
                        Имя=имя,
                        Отчество=отчество or "",
                        Дата_рождения=дата_рождения,
                        Пол=пол_obj,
                        Гражданство=гражданство_obj,
                        Серия_паспорта=серия or '',
                        Номер_паспорта=номер_паспорта,
                        ИНН=инн,
                        Номер_СНИЛС=снилс or '',
                        Телефон=телефон or '',
                        Email=email or ''
                    )
            
            if listeners_count == Слушатели.objects.all().count():
                messages.warning(request, "Из таблицы Excel не было добавлено новых данных.")
            else:
                messages.success(request, f"Успешно добавлены новые данные.")
        except Exception as e:
            messages.error(request, f"Ошибка при открытии таблицы Excel: {e}")
    
    return redirect('student_list')


def адреса_слушателей_view(request):
    if request.method == "POST":
        try:
            слушатель_id = request.POST.get('Слушатель_id')
            улица_id = request.POST.get('Улица_id')
            индекс_id = request.POST.get('Почтовый_индекс_id')
            
            if not слушатель_id or not улица_id or not индекс_id:
                messages.error(request, "Пожалуйста, заполните все обязательные поля!")
                return redirect('listener_addresses')
            
            слушатель = get_object_or_404(Слушатели, id=слушатель_id)
            улица = get_object_or_404(Улицы, id=улица_id)
            индекс = get_object_or_404(Почтовые_индексы, id=индекс_id)

            адрес, created = Адреса.objects.get_or_create(
                улица=улица,
                Почтовый_индекс=индекс,
                Номер_дома=request.POST.get('Номер_дома')
            )
            if Адреса_слушателей.objects.filter(Слушатель=слушатель).exists():
                messages.warning(request, "Этот человек уже есть в таблице адресов!")
            else:
                Адреса_слушателей.objects.create(Слушатель=слушатель, Адрес=адрес)
            return redirect('listener_addresses')
        except IntegrityError:
            messages.error(request, "Для этого человека уже задан адрес!")
        except Exception as e:
            messages.error(request, f"Ошибка при добавлении адреса: {str(e)}")
            return redirect('listener_addresses')
    
    адреса = Адреса_слушателей.objects.select_related(
        'Слушатель', 'Адрес__улица__Название',
        'Адрес__улица__Населенный_пункт__Район__Регион__Страна',
        'Адрес__Почтовый_индекс'
    )
    russia = Страны.objects.get(Краткое_название='Россия')
    слушатели_data = list(
        Слушатели.objects.all().values('id', 'Фамилия', 'Имя', 'Отчество', 'ИНН', 'Дата_рождения')
    )
    # Конвертируем даты в строки для JSON
    for item in слушатели_data:
        if item.get('Дата_рождения'):
            item['Дата_рождения'] = item['Дата_рождения'].strftime('%Y-%m-%d')
    return render(request, 'main/ListenerAddresses.html', {
        'страны': Страны.objects.all(),
        'russia_id': russia.id,
        'адреса': адреса,
        'слушатели_json': json.dumps(слушатели_data, ensure_ascii=False),
        'слушатели': Слушатели.objects.all()
    })


def delete_listener_address(request, id):
    obj = get_object_or_404(Адреса_слушателей, id=id)
    obj.delete()
    return redirect('listener_addresses')
