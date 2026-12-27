"""
Views для управления организациями.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
from django.core.serializers.json import DjangoJSONEncoder
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from io import BytesIO
import json

from ..models import (
    Организации, Слушатели, Человек_организация,
    Улицы, Почтовые_индексы, Адреса, Адреса_организаций
)
from django.db.utils import IntegrityError
from ..decorators import require_role, require_admin, require_methodist_or_admin


@require_methodist_or_admin
def организации_view(request):
    """Управление организациями."""
    if request.method == 'POST':
        if 'submit_организация' in request.POST:
            if Организации.objects.filter(ИНН=request.POST.get('ИНН')).exists():
                messages.warning(request, f"Организация с ИНН {request.POST.get('ИНН')} уже есть в базе данных!")
            elif request.POST.get('ОГРН') and Организации.objects.filter(ОГРН=request.POST.get('ОГРН')).exists():
                messages.warning(request, f"Организация с ОГРН {request.POST.get('ОГРН')} уже есть в базе данных!")
            else:
                Организации.objects.create(
                    Название=request.POST.get('Название'),
                    ИНН=request.POST.get('ИНН'),
                    ОГРН=request.POST.get('ОГРН'),
                    Телефон=request.POST.get('Телефон'),
                    Email=request.POST.get('Email'),
                )
                messages.success(request, "Организация успешно добавлена!")
                return redirect('organisation_list')
        elif 'submit_привязка' in request.POST:
            слушатель_id = request.POST.get('Слушатель_id')
            организация_id = request.POST.get('Организация_id')
            должность = request.POST.get('Должность')
            
            if слушатель_id:
                уже_привязан = Человек_организация.objects.filter(
                    Слушатель_id=слушатель_id
                ).select_related('Организация', 'Слушатель').first()
                
                if уже_привязан:
                    фио = f"{уже_привязан.Слушатель.Фамилия} {уже_привязан.Слушатель.Имя} {уже_привязан.Слушатель.Отчество}"
                    messages.error(request, f"{фио} уже привязан к {уже_привязан.Организация.Название}!")
                    return redirect('organisation_list')
            
            if Человек_организация.objects.filter(
                    Слушатель_id=слушатель_id,
                    Организация_id=организация_id,
                    Должность=должность,
            ).exists():
                messages.warning(request, "Эта привязка уже есть в базе данных!")
            else:
                Человек_организация.objects.create(
                    Слушатель_id=слушатель_id,
                    Организация_id=организация_id,
                    Должность=должность,
                )
                messages.success(request, "Привязка создана!")
                return redirect('organisation_list')
    
    слушатели_data = list(
        Слушатели.objects.all().values('id', 'Фамилия', 'Имя', 'Отчество', 'ИНН', 'Дата_рождения')
    )
    for item in слушатели_data:
        if item.get('Дата_рождения'):
            item['Дата_рождения'] = item['Дата_рождения'].strftime('%Y-%m-%d')
    
    организации_data = list(
        Организации.objects.all().values('id', 'Название')
    )
    
    return render(request, 'main/OrganisationList.html', {
        'слушатели_json': json.dumps(слушатели_data, ensure_ascii=False),
        'организации_json': json.dumps(организации_data, ensure_ascii=False),
        'организации': Организации.objects.all(),
        'привязки': Человек_организация.objects.all(),
    })


@require_role('admin')
def delete_organisation(request, id):
    org = get_object_or_404(Организации, id=id)
    if Человек_организация.objects.filter(Организация=org).exists():
        messages.error(request, "Удаление отменено — есть зависимые записи!")
    else:
        org.delete()
        messages.success(request, "Организация удалена.")
    return redirect('organisation_list')


@require_role('admin')
def delete_org_linking(request, id):
    get_object_or_404(Человек_организация, id=id).delete()
    return redirect('organisation_list')


@require_role('admin')
def export_organisations_XLSX(request):
    try:
        # Получаем выбранные организации из AJAX-запроса
        if request.method == 'POST':
            try:
                data = json.loads(request.body)
                org_ids = data.get('ids', [])
            except (json.JSONDecodeError, AttributeError):
                org_ids = []
        else:
            org_ids = []

        wb = Workbook()
        ws = wb.active
        ws.append([
            "Сотрудник", "Должность", "Название организации", "ИНН организации",
            "ОГРН организации", "Телефон организации", "Email организации"
        ])

        if org_ids:
            # Экспортируем только сотрудников выбранных организаций
            привязки = Человек_организация.objects.filter(
                Организация_id__in=org_ids
            ).select_related('Слушатель', 'Организация')
        else:
            # Если ничего не выбрано — экспортируем всех
            привязки = Человек_организация.objects.all().select_related(
                'Слушатель',
                'Организация'
            )

        for чел_орг in привязки:
            ws.append([
                f"{чел_орг.Слушатель.Фамилия} {чел_орг.Слушатель.Имя} {чел_орг.Слушатель.Отчество or ''} (ИНН: {чел_орг.Слушатель.ИНН})",
                чел_орг.Должность,
                чел_орг.Организация.Название,
                чел_орг.Организация.ИНН,
                чел_орг.Организация.ОГРН,
                чел_орг.Организация.Телефон or '',
                чел_орг.Организация.Email or '',
            ])

        for column_cells in ws.columns:
            length = max(
                len(str(cell.value)) if cell.value else 0 for cell in column_cells
            )
            column_letter = get_column_letter(column_cells[0].column)
            ws.column_dimensions[column_letter].width = length + 2

        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = (
            'attachment; filename="Сотрудники_организаций.xlsx"'
        )

        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response.write(output.read())
        return response
    except Exception as e:
        return JsonResponse({"error": f"Ошибка: {str(e)}"}, status=500)


@require_role('admin')
def адреса_организаций_view(request):
    if request.method == "POST":
        try:
            организация_id = request.POST.get('Организация')
            улица_id = request.POST.get('Улица_id')
            индекс_id = request.POST.get('Почтовый_индекс_id')
            
            if not организация_id or not улица_id or not индекс_id:
                messages.error(request, "Пожалуйста, заполните все обязательные поля!")
                return redirect('organisation_addresses')
            
            организация = get_object_or_404(Организации, id=организация_id)
            улица = get_object_or_404(Улицы, id=улица_id)
            индекс = get_object_or_404(Почтовые_индексы, id=индекс_id)

            адрес, created = Адреса.objects.get_or_create(
                улица=улица,
                Почтовый_индекс=индекс,
                Номер_дома=request.POST.get('Номер_дома')
            )
            if Адреса_организаций.objects.filter(Организация=организация).exists():
                messages.warning(request, "У этой организации уже есть адрес!")
            else:
                Адреса_организаций.objects.create(Организация=организация, Адрес=адрес)
            return redirect('organisation_addresses')
        except IntegrityError:
            messages.error(request, "Для этой организации уже задан адрес!")
        except Exception as e:
            messages.error(request, f"Ошибка при добавлении адреса: {str(e)}")
            return redirect('organisation_addresses')
    
    адреса = Адреса_организаций.objects.select_related(
        'Организация', 'Адрес__улица__Название',
        'Адрес__улица__Населенный_пункт__Район__Регион',
        'Адрес__Почтовый_индекс'
    )
    организации_list = Организации.objects.all()
    организации_json = json.dumps(
        [{'id': о.id, 'Название': о.Название, 'ИНН': о.ИНН or '-'} for о in организации_list],
        ensure_ascii=False
    )
    return render(request, 'main/OrganisationAddresses.html', {
        'адреса': адреса,
        'организации_json': организации_json
    })


@require_role('admin')
def delete_organisation_address(request, id):
    get_object_or_404(Адреса_организаций, id=id).delete()
    return redirect('organisation_addresses')


@require_role('admin')
def export_organisation_addresses_XLSX(request):
    """Экспорт адресов организаций в Excel."""
    try:
        wb = Workbook()
        ws = wb.active
        ws.append(["Организация", "ИНН", "Регион", "Район", "Населённый пункт", "Улица", "Номер дома", "Почтовый индекс"])
        
        for адрес in Адреса_организаций.objects.select_related('Организация', 'Адрес__улица__Населенный_пункт', 'Адрес__Почтовый_индекс'):
            addr = адрес.Адрес
            нп = addr.улица.Населенный_пункт
            район = нп.Район if нп else None
            регион = нп.Регион if нп else (район.Регион if район else None)
            индекс = адрес.Адрес.Почтовый_индекс
            
            ws.append([
                адрес.Организация.Название,
                адрес.Организация.ИНН or "-",
                регион.Название if регион else "-",
                район.Название if район else "-",
                нп.Название if нп else "-",
                addr.улица.Название.Название if addr.улица else "-",
                addr.Номер_дома or "-",
                индекс.Индекс if индекс else "-"
            ])
        
        for col in ws.columns:
            max_length = max(len(str(cell.value)) if cell.value else 0 for cell in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = max_length + 2
        
        response = HttpResponse(
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
        response["Content-Disposition"] = 'attachment; filename="Адреса_организаций.xlsx"'
        
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        response.write(output.read())
        return response
    except Exception as e:
        return JsonResponse({"error": f"Ошибка при генерации Excel: {str(e)}"}, status=500)
