"""
Views для управления группами и курсами.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import Q
from openpyxl import Workbook
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from io import BytesIO
import json
import openpyxl
from datetime import datetime
from docx import Document
from docx.shared import Pt, Inches, Mm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_ORIENT

from ..models import Группы, \
    Курсы, \
    Типы_курсов, \
    Слушатели, \
    Человек_группа, \
    Статусы, \
    Месяцы, \
    Материалы_курсов
from ..forms import ГруппаForm
from ..decorators import require_role, require_methodist_or_admin


def группы_view(request):
    """Управление группами."""
    if request.method == 'POST':
        if 'submit_группа' in request.POST:
            форма = ГруппаForm(request.POST)
            if форма.is_valid():
                if Группы.objects.filter(Курс_id=request.POST.get('Курс')).exists():
                    messages.warning(
                        request,
                        "Такая группа уже существует для этого курса!"
                    )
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

    return render(
        request, 'main/GroupList.html', {
            'курсы': Курсы.objects.all(),
            'слушатели': Слушатели.objects.all(),
            'слушатели_json': json.dumps(
                list(
                    Слушатели.objects.all().values(
                        'id',
                        'Фамилия',
                        'Имя',
                        'Отчество',
                        'ИНН'
                    )
                ),
                ensure_ascii=False
            ),
            'группы': Группы.objects.all(),
            'группы_json': json.dumps(
                [{'id': г.id, 'Название': f"{г.Курс.Название}"} for г in
                    Группы.objects.all().select_related('Курс')],
                ensure_ascii=False
            ),
            'Человек_группа': Человек_группа.objects.all(),
            'статусы': Статусы.objects.all(),
            'форма_группы': ГруппаForm(),
        }
    )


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

    return render(
        request, 'main/CourseList.html', {
            'типы_курсов': Типы_курсов.objects.all(),
            'курсы': Курсы.objects.all(),
        }
    )


@require_methodist_or_admin
def delete_group(request, id):
    группа = get_object_or_404(Группы, id=id)
    if Человек_группа.objects.filter(Группа=группа).exists():
        messages.error(request, "Удаление отменено — есть зависимые записи!")
    else:
        группа.delete()
        messages.success(request, "Группа удалена.")
    return redirect('group_list')


@require_methodist_or_admin
def delete_group_linking(request, id):
    get_object_or_404(Человек_группа, id=id).delete()
    return redirect('group_list')


@require_methodist_or_admin
def delete_course(request, id):
    курс = get_object_or_404(Курсы, id=id)
    if Группы.objects.filter(Курс=курс).exists() \
            or Материалы_курсов.objects.filter(Курс=курс).exists():
        messages.error(request, "Удаление отменено — есть зависимые записи!")
    else:
        курс.delete()
        messages.success(request, "Курс удален.")
    return redirect('course_list')


@require_methodist_or_admin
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
            length = max(
                len(str(cell.value)) if cell.value else 0 for cell in column_cells
            )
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


@require_methodist_or_admin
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
            ws.column_dimensions[get_column_letter(col[0].column)].width = (
                max_length + 2
            )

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


@require_methodist_or_admin
def save_test_result(request):
    """Сохранение результата теста через AJAX."""
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            link_id = data.get('link_id')
            result = data.get('result')

            if not link_id:
                return JsonResponse({"error": "Не указан link_id"}, status=400)

            if result is not None:
                try:
                    result = int(result)
                    if result < 0 or result > 100:
                        return JsonResponse(
                            {"error": "Результат должен быть от 0 до 100"},
                            status=400
                        )
                except (ValueError, TypeError):
                    return JsonResponse(
                        {"error": "Некорректное значение результата"},
                        status=400
                    )

            linking = get_object_or_404(Человек_группа, id=link_id)
            linking.Результат_теста = result
            linking.save()

            return JsonResponse({"success": True})
        except Exception as e:
            return JsonResponse({"error": str(e)}, status=500)

    return JsonResponse({"error": "Метод не разрешён"}, status=405)


@require_methodist_or_admin
def generate_training_record(request):
    """Генерация ведомости электронного обучения."""
    try:
        data = json.loads(request.body)
        group_ids = data.get('ids', [])

        if not group_ids:
            return JsonResponse({"error": "Не выбрана группа"}, status=400)

        doc = Document()

        section = doc.sections[0]
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Inches(11.69)
        section.page_height = Inches(8.27)
        section.left_margin = Inches(0.7)
        section.right_margin = Inches(0.7)
        section.top_margin = Inches(0.8)
        section.bottom_margin = Inches(0.8)

        style = doc.styles['Normal']
        font = style.font
        font.name = 'Times New Roman'
        font.size = Pt(12)

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run('Автономная некоммерческая организация дополнительного профессионального образования')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run('«Сибирская академия профессионального обучения»')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.bold = True

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run('Ведомость электронного обучения')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        run.bold = True

        группы = Группы.objects.select_related('Курс', 'Курс__Тип').filter(
            id__in=group_ids
        )

        if not группы.exists():
            return JsonResponse({"error": "Группы не найдены"}, status=400)

        привязки_по_курсу = {}
        for группа in группы:
            привязки = Человек_группа.objects.filter(
                Группа=группа
            ).select_related('Слушатель', 'Статус')

            if привязки.exists():
                курс = группа.Курс
                if курс.id not in привязки_по_курсу:
                    привязки_по_курсу[курс.id] = {
                        'курс': курс,
                        'группа': группа,
                        'привязки': привязки
                    }

        if not привязки_по_курсу:
            return JsonResponse(
                {"error": "В выбранных группах нет слушателей"},
                status=400
            )

        now = datetime.now()
        months_ru = {
            'January': 'января', 'February': 'февраля', 'March': 'марта',
            'April': 'апреля', 'May': 'мая', 'June': 'июня',
            'July': 'июля', 'August': 'августа', 'September': 'сентября',
            'October': 'октября', 'November': 'ноября', 'December': 'декабря'
        }

        for idx_курс, (курс_id, данные) in enumerate(привязки_по_курсу.items(), 1):
            курс = данные['курс']
            группа = данные['группа']
            привязки = данные['привязки']

            if idx_курс > 1:
                doc.add_page_break()

            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = p.add_run(f'Группа №{группа.id}')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

            p = doc.add_paragraph()
            run = p.add_run(f'Курс: {курс.Название}')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

            p = doc.add_paragraph()
            run = p.add_run(f'Программа: {курс.Тип.Название}')
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

            headers = ['№ п/п', 'ФИО', 'Дата', 'Текущий статус', 'Результат (%)']
            table = doc.add_table(rows=1, cols=5)
            table.style = 'Table Grid'

            for i, header in enumerate(headers):
                cell = table.rows[0].cells[i]
                p = cell.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(header)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)
                run.bold = True

            for idx, чел_группа in enumerate(привязки, 1):
                row = table.add_row().cells
                слушатель = чел_группа.Слушатель

                p = row[0].paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(str(idx))
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)

                fio = f'{слушатель.Фамилия} {слушатель.Имя} {слушатель.Отчество or ""}'
                p = row[1].paragraphs[0]
                run = p.add_run(fio)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)

                if чел_группа.Дата_зачисления:
                    date_val = чел_группа.Дата_зачисления.strftime('%d %B %Y г. %H:%M')
                else:
                    date_val = now.strftime('%d %B %Y г. %H:%M')

                date_parts = date_val.split()
                if len(date_parts) >= 5:
                    month_en = date_parts[1]
                    month_ru = months_ru.get(month_en, month_en)
                    date_val = f'{date_parts[0]} {month_ru} {date_parts[2]} г. {date_parts[4]}'

                p = row[2].paragraphs[0]
                run = p.add_run(date_val)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)

                p = row[3].paragraphs[0]
                run = p.add_run(чел_группа.Статус.Название)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)

                result_val = (
                    чел_группа.Результат_теста if чел_группа.Результат_теста is not None else '-'
                )
                p = row[4].paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = p.add_run(str(result_val))
                run.font.name = 'Times New Roman'
                run.font.size = Pt(10)

        doc.add_paragraph()
        p = doc.add_paragraph()
        run = p.add_run('Куратор обучения _________________ / _________________')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run('Подпись                                              ФИО')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)

        #Дата
        date_str = now.strftime('%d %B %Y г. %H:%M')
        date_parts = date_str.split()
        if len(date_parts) >= 5:
            month_en = date_parts[1]
            month_ru = months_ru.get(month_en, month_en)
            date_str = f'{date_parts[0]} {month_ru} {date_parts[2]} г. {date_parts[4]}'

        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        run = p.add_run(date_str)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)



        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)

        response = HttpResponse(
            buf.read(),
            content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document'
        )
        response['Content-Disposition'] = 'attachment; filename="Ведомость_электронного_обучения.docx"'
        return response

    except Exception as e:
        return JsonResponse({"success": False, "message": str(e)}, status=500)


def import_groups_XLSX(request):
    """Импорт групп и привязок из Excel."""
    groups_count = Группы.objects.all().count()
    group_links_count = Человек_группа.objects.all().count()

    if request.method == "POST" and request.FILES.get("excel_file"):
        try:
            file = request.FILES["excel_file"]
            wb = openpyxl.load_workbook(file)
            ws = wb.active

            rows = list(ws.iter_rows(min_row=2, values_only=True))
            for row in rows:
                слушатель, статус, группа_id, курс, тип_курса = row[:5]

                if "(ИНН:" not in слушатель:
                    continue

                фио, инн = слушатель.split("(ИНН:")
                фио_parts = фио.strip().split()
                фамилия = фио_parts[0]
                имя = фио_parts[1] if len(фио_parts) > 1 else ""
                отчество = фио_parts[2] if len(фио_parts) > 2 else ""
                инн = инн.strip(") ").strip()

                курс_obj = Курсы.objects.filter(Название=курс).first()
                статус_obj = Статусы.objects.filter(Название=статус).first()

                if not курс_obj or not статус_obj:
                    continue

                слушатель_obj, _ = Слушатели.objects.get_or_create(
                    ИНН=инн,
                    defaults={
                        "Фамилия": фамилия,
                        "Имя": имя,
                        "Отчество": отчество,
                    },
                )

                группа, _ = Группы.objects.get_or_create(
                    id=группа_id,
                    defaults={"Курс": курс_obj},
                )

                Человек_группа.objects.get_or_create(
                    Слушатель=слушатель_obj,
                    Группа=группа,
                    Статус=статус_obj
                )

            if groups_count == Группы.objects.all().count() and group_links_count == Человек_группа.objects.all().count():
                messages.warning(
                    request,
                    "Из таблицы Excel не было добавлено новых данных."
                )
            else:
                messages.success(request, "Успешно добавлены новые данные.")
            return redirect("group_list")
        except Exception as e:
            return JsonResponse(
                {"error": f"Ошибка при импорте из Excel: {str(e)}"},
                status=400
            )

    return redirect("group_list")


def import_courses_XLSX(request):
    """Импорт курсов из Excel."""
    courses_count = Курсы.objects.all().count()

    if request.method == 'POST' and request.FILES.get('excel_file'):
        excel_file = request.FILES['excel_file']
        try:
            wb = openpyxl.load_workbook(excel_file)
            sheet = wb.active

            for row in sheet.iter_rows(min_row=2, values_only=True):
                название, тип, число_часов = row[:3]
                тип_obj = Типы_курсов.objects.filter(Название__iexact=тип).first()

                if Курсы.objects.filter(Название=название, Тип=тип_obj).exists():
                    continue

                if название and тип_obj and число_часов:
                    Курсы.objects.create(
                        Название=название,
                        Тип=тип_obj,
                        Объём_часов=число_часов
                    )

            if courses_count == Курсы.objects.all().count():
                messages.warning(
                    request,
                    "Из таблицы Excel не было добавлено новых данных."
                )
            else:
                messages.success(request, "Успешно добавлены новые данные.")
        except Exception as e:
            messages.error(request, f"Ошибка при открытии таблицы Excel: {e}")

    return redirect('course_list')
