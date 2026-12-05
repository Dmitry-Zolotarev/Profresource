"""
Views для генерации документов.
"""

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from django.db.models import F, Q, Prefetch
import json
import zipfile
from io import BytesIO
from datetime import date
from docx import Document
from docx.shared import Mm, Pt, Inches
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
import hashlib

from ..models import Группы, Человек_группа, Статусы, Месяцы, Страны, Приказы, Протоколы, Организации, Человек_организация, Курсы


def today_date():
    month = Месяцы.objects.get(id=date.today().month).Название
    return f"{date.today().day} {month} {date.today().year} г."


def training_record(request):
    try:
        doc = Document()
        section = doc.sections[0]
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_width = Mm(297)
        section.page_height = Mm(210)
        section.left_margin = Mm(10)
        section.right_margin = Mm(10)
        section.top_margin = Mm(15)
        section.bottom_margin = Mm(15)

        org_paragraph = doc.add_paragraph()
        org_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = org_paragraph.add_run('Автономная некоммерческая организация дополнительного профессионального образования\n')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        run = org_paragraph.add_run('«Сибирская академия профессионального обучения»')
        run.font.name = 'Times New Roman'
        run.font.size = Pt(14)
        run.bold = True

        heading = doc.add_paragraph("Ведомость электронного обучения от " + today_date())
        heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
        heading.runs[0].font.name = 'Times New Roman'
        heading.runs[0].font.size = Pt(14)

        body_unicode = request.body.decode('utf-8')
        ids = json.loads(body_unicode).get('ids', [])
        группы = Группы.objects.filter(id__in=ids).select_related('Курс', 'Курс__Тип')

        for группа in группы:
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.add_run(f"Группа №{группа.id} — {группа.Курс.Название} ({группа.Курс.Тип.Название})")
            for run in p.runs:
                run.font.name = 'Times New Roman'
                run.font.size = Pt(12)

            привязки = Человек_группа.objects.filter(Группа=группа).select_related('Слушатель', 'Статус')
            if not привязки.exists():
                paragraph = doc.add_paragraph("Слушателей нет")
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                paragraph.runs[0].font.name = 'Times New Roman'
                paragraph.runs[0].font.size = Pt(12)
                continue

            headers = ['Слушатель', 'Статус']
            table = doc.add_table(rows=1, cols=len(headers))
            table.style = 'Table Grid'

            for i, text in enumerate(headers):
                cell = table.rows[0].cells[i]
                paragraph = cell.paragraphs[0]
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = paragraph.add_run(text)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(12)

            for привязка in привязки:
                слушатель = привязка.Слушатель
                row = table.add_row().cells
                values = [
                    f"{слушатель.Фамилия} {слушатель.Имя} {слушатель.Отчество or ''} (ИНН: {слушатель.ИНН})",
                    привязка.Статус.Название
                ]
                for i, text in enumerate(values):
                    cell = row[i]
                    paragraph = cell.paragraphs[0]
                    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    run = paragraph.add_run(text)
                    run.font.name = 'Times New Roman'
                    run.font.size = Pt(12)

        director = doc.add_paragraph("\nДиректор" + (' ' * 50) + "В.Н. Котлов")
        director.alignment = WD_ALIGN_PARAGRAPH.CENTER
        director.runs[0].font.name = 'Times New Roman'
        director.runs[0].font.size = Pt(14)

        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)
        response = HttpResponse(buf.read(), content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        response['Content-Disposition'] = 'attachment;'
        return response

    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=500)


def order(request):
    try:
        data = json.loads(request.body)
        ids = data.get("ids", [])
        param = data.get("type")

        if not ids or len(ids) != 1:
            return JsonResponse({"error": "Выберите одну группу!"}, status=400)

        группа = Группы.objects.get(id=ids[0])
        participants = Человек_группа.objects.filter(Группа=группа)

        doc = Document()
        section = doc.sections[0]
        section.orientation = WD_ORIENT.LANDSCAPE
        section.page_height = Mm(297)
        section.page_width = Mm(210)
        section.left_margin = Mm(10)
        section.right_margin = Mm(10)
        section.top_margin = Mm(15)
        section.bottom_margin = Mm(15)

        header = doc.add_paragraph()
        header.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = header.add_run("Автономная некоммерческая организация\nдополнительного профессионального образования\n")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run = header.add_run("«Сибирская академия профессионального обучения»")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.bold = True

        participant_ids = sorted(str(p.Слушатель.id) for p in participants)
        hash_input = str(группа.id) + ''.join(participant_ids) + str(param) + today_date()
        order_hash = int(int(hashlib.md5(hash_input.encode('utf-8')).hexdigest(), 16)) % (2 ** 31)

        order, created = Приказы.objects.get_or_create(Hash=order_hash)
        order_number = f"{order.id}з" if param == 1 else f"{order.id}о"
        title = doc.add_paragraph(f"Приказ №{order_number}")
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        title.runs[0].font.name = 'Times New Roman'
        title.runs[0].font.size = Pt(14)
        title.runs[0].bold = True

        date_p = doc.add_paragraph("г. Абакан" + ' ' * 50 + today_date())
        date_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        date_p.runs[0].font.name = 'Times New Roman'
        date_p.runs[0].font.size = Pt(12)

        if param == 1:
            intro_text = "О зачислении в число слушателей\nобразовательных программ\n"
            law_text = "В соответствии со ст. 53 Федерального закона «Об образовании в Российской Федерации» от 29.12.2012г. №273-ФЗ"
        else:
            intro_text = "Об отчислении слушателей\nи выдаче документов\nустановленного образца\n"
            law_text = "В связи с успешным завершением обучения, в соответствии со ст. 61 Федерального закона «Об образовании в Российской Федерации» от 29.12.2012г. №273-ФЗ"
        
        intro = doc.add_paragraph(intro_text)
        intro.alignment = WD_ALIGN_PARAGRAPH.CENTER
        intro.runs[0].font.name = 'Times New Roman'
        intro.runs[0].font.size = Pt(12)

        law = doc.add_paragraph(law_text)
        law.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        law.paragraph_format.first_line_indent = Mm(10)
        law.runs[0].font.name = 'Times New Roman'
        law.runs[0].font.size = Pt(12)

        pzv = doc.add_paragraph("ПРИКАЗЫВАЮ")
        pzv.alignment = WD_ALIGN_PARAGRAPH.CENTER
        pzv.runs[0].font.name = 'Times New Roman'
        pzv.runs[0].font.size = Pt(12)
        pzv.runs[0].bold = True

        if param == 1:
            body_text = f"1. Зачислить в число обучающихся по программе «{группа.Курс.Название}» следующих слушателей:"
        else:
            body_text = f"1. Слушателей, прошедших обучение по программе «{группа.Курс.Название}», отчислить и выдать документы установленного образца:"

        body = doc.add_paragraph(body_text)
        body.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        body.paragraph_format.first_line_indent = Mm(10)
        body.paragraph_format.space_after = Pt(4)
        body.runs[0].font.name = 'Times New Roman'
        body.runs[0].font.size = Pt(12)

        for p in participants:
            p.Статус_id = param
            p.save()
            p_line = doc.add_paragraph(f"{p.Слушатель.Фамилия} {p.Слушатель.Имя} {p.Слушатель.Отчество or ''}")
            p_line.paragraph_format.left_indent = Mm(10)
            p_line.paragraph_format.space_after = Pt(0)
            p_line.paragraph_format.space_before = Pt(0)
            p_line.runs[0].font.name = 'Times New Roman'
            p_line.runs[0].font.size = Pt(12)

        control = doc.add_paragraph("2. Контроль за исполнением настоящего приказа оставляю за собой.")
        control.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        control.paragraph_format.left_indent = Mm(10)
        control.paragraph_format.space_before = Pt(4)
        control.runs[0].font.name = 'Times New Roman'
        control.runs[0].font.size = Pt(12)

        director = doc.add_paragraph("\nДиректор" + (' ' * 50) + "В.Н. Котлов")
        director.alignment = WD_ALIGN_PARAGRAPH.CENTER
        director.runs[0].font.name = 'Times New Roman'
        director.runs[0].font.size = Pt(12)

        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)
        response = HttpResponse(buf.read(), content_type='application/vnd.openxmlformats-officedocument.wordprocessingml.document')
        response['Content-Disposition'] = 'attachment;"'
        return response

    except Exception as e:
        return JsonResponse({'success': False, 'message': str(e)}, status=500)


def generate_protocol_doc(организация):
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Mm(210)
    section.page_height = Mm(297)
    section.left_margin = Mm(10)
    section.right_margin = Mm(10)
    section.top_margin = Mm(15)
    section.bottom_margin = Mm(15)

    org_paragraph = doc.add_paragraph()
    org_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = org_paragraph.add_run('Автономная некоммерческая организация\nдополнительного профессионального образования\n')
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    run = org_paragraph.add_run('«Сибирская академия профессионального обучения»')
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)
    run.bold = True

    сотрудники = Человек_организация.objects.filter(Организация=организация)
    participant_ids = sorted(str(p.Слушатель.id) for p in сотрудники)
    hash_input = str(организация.id) + ''.join(participant_ids) + today_date()
    protocol_hash = int(int(hashlib.md5(hash_input.encode('utf-8')).hexdigest(), 16)) % (2 ** 31)

    protocol, created = Протоколы.objects.get_or_create(Hash=protocol_hash)
    heading = doc.add_paragraph(f"Протокол №{protocol.id} от {today_date()}\n\nзаседания комиссии по проверке знаний требований охраны труда работников\n\n{организация.Название}")
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.runs[0].font.name = 'Times New Roman'
    heading.runs[0].font.size = Pt(12)

    decision = doc.add_paragraph("В соответствии с приказом директора АНО ДПО «САПО» №3 от 05 июля 2024 г.\nкомиссия в составе:\n\nПредседатель: Котлов В.Н. – Директор\nЧлены комиссии: Райков Т.Г. – Заместитель директора по развитию\nАзиханова Р.И. – Методист\n\nпровела проверку знаний требований охраны труда по программам:")
    decision.alignment = WD_ALIGN_PARAGRAPH.LEFT
    decision.paragraph_format.left_indent = Mm(10)
    decision.runs[0].font.name = 'Times New Roman'
    decision.runs[0].font.size = Pt(12)

    headers = ['Ф.И.О.', 'Должность', 'Подпись проверяемого']
    for курс in Курсы.objects.all():
        чел_группа = Человек_группа.objects.filter(Группа__in=Группы.objects.filter(Курс=курс))
        слушатели = чел_группа.values_list('Слушатель__id', flat=True)
        сотрудники = Человек_организация.objects.filter(Слушатель__id__in=слушатели, Организация=организация)

        if сотрудники.count() == 0:
            continue

        course = doc.add_paragraph(f"{курс.id}. {курс.Название}, в объёме {курс.Объём_часов} часов.")
        course.paragraph_format.space_before = Pt(10)
        course.paragraph_format.space_after = Pt(0)
        course.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        course.paragraph_format.first_line_indent = Mm(10)
        course.runs[0].font.name = 'Times New Roman'
        course.runs[0].font.size = Pt(12)

        table = doc.add_table(rows=1, cols=len(headers))
        table.style = 'Table Grid'

        for i, text in enumerate(headers):
            paragraph = table.rows[0].cells[i].paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(text)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

        for i, привязка in enumerate(сотрудники):
            row = table.add_row().cells
            values = [
                f"{привязка.Слушатель.Фамилия} {привязка.Слушатель.Имя} {привязка.Слушатель.Отчество or ''}",
                привязка.Должность, ''
            ]
            for j, text in enumerate(values):
                cell = row[j]
                paragraph = cell.paragraphs[0]
                paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = paragraph.add_run(text)
                run.font.name = 'Times New Roman'
                run.font.size = Pt(12)

    director = doc.add_paragraph("\nПредседатель" + (' ' * 55) + "В.Н. Котлов")
    director.alignment = WD_ALIGN_PARAGRAPH.LEFT
    director.paragraph_format.left_indent = Mm(10)
    director.runs[0].font.name = 'Times New Roman'
    director.runs[0].font.size = Pt(12)

    members = doc.add_paragraph("Члены комиссии" + (' ' * 50) + "Т.Г. Райков, Р.И. Азиханова")
    members.alignment = WD_ALIGN_PARAGRAPH.LEFT
    members.paragraph_format.left_indent = Mm(10)
    members.runs[0].font.name = 'Times New Roman'
    members.runs[0].font.size = Pt(12)
    return doc


def generate_certificate_doc(организация):
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Mm(297)
    section.page_height = Mm(210)
    section.left_margin = Mm(15)
    section.right_margin = Mm(30)
    section.top_margin = Mm(15)
    section.bottom_margin = Mm(15)

    привязки = Человек_организация.objects.filter(Организация=организация).select_related('Слушатель')
    table = doc.add_table(rows=0, cols=2)
    table.style = 'Table Grid'

    for привязка in привязки:
        row = table.add_row().cells
        left = row[0]
        left_para = left.paragraphs[0]
        left_para.alignment = WD_ALIGN_PARAGRAPH.CENTER

        run = left_para.add_run(
            "Автономная некоммерческая организация\n"
            "дополнительного профессионального образования\n"
            "«Сибирская академия профессионального обучения»\n"
        )
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)
        run.bold = True

        run = left_para.add_run("(Лицензия Министерства образования и науки РХ №Л035-01237-19/00257225 от 18.05.2017 г.)\n\n")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(6)

        run = left_para.add_run(f"УДОСТОВЕРЕНИЕ № {привязка.id}\n")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)
        run.bold = True

        fio_table = left.add_table(rows=3, cols=2)
        fio_table.style = 'Table Grid'

        fields = [("Фамилия", привязка.Слушатель.Фамилия),
                  ("Имя", привязка.Слушатель.Имя),
                  ("Отчество", привязка.Слушатель.Отчество or '')]

        for i, (label, value) in enumerate(fields):
            label_cell = fio_table.cell(i, 0)
            value_cell = fio_table.cell(i, 1)

            label_para = label_cell.paragraphs[0]
            value_para = value_cell.paragraphs[0]

            run = label_para.add_run(label)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

            run = value_para.add_run(value)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)
            run.bold = True

        p = left.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = p.add_run(f"{привязка.Должность}\n\n{организация.Название}\n")
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)

        right = row[1]
        title = right.paragraphs[0]
        title.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = title.add_run("Прошел обучение и проверку знаний требований охраны труда по программам:")
        title.paragraph_format.space_after = Pt(4)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(10)

        курс_группы = Человек_группа.objects.filter(Слушатель=привязка.Слушатель).select_related("Группа__Курс")
        курсы_уникальные = set()
        for i, запись in enumerate(курс_группы):
            запись.Статус_id = 2
            if запись.Группа.Курс.id in курсы_уникальные:
                continue
            курсы_уникальные.add(запись.Группа.Курс.id)
            string = f"{i + 1}. {запись.Группа.Курс.Название}, в объёме {запись.Группа.Курс.Объём_часов} часов"
            if i < len(курс_группы) - 1:
                string += ';'
            else:
                string += '.'
            p = right.add_paragraph(string)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            p.paragraph_format.first_line_indent = Mm(5)
            run = p.runs[0]
            run.font.name = 'Times New Roman'
            run.font.size = Pt(9)

        protocol = right.add_paragraph()
        protocol.alignment = WD_ALIGN_PARAGRAPH.LEFT
        protocol.paragraph_format.space_before = Pt(6)
        protocol.paragraph_format.space_after = Pt(6)
        run1 = protocol.add_run("Протокол №")
        run1.font.name = 'Times New Roman'
        run1.font.size = Pt(10)
        run2 = protocol.add_run(f"{Протоколы.objects.last().id} от {today_date()}")
        run2.font.name = 'Times New Roman'
        run2.font.size = Pt(10)
        run2.bold = True

        director = right.add_paragraph("Директор" + (' ' * 50) + "Котлов В.Н.")
        director.alignment = WD_ALIGN_PARAGRAPH.LEFT
        director.runs[0].font.name = 'Times New Roman'
        director.runs[0].font.size = Pt(10)
    return doc


def generate_vedomost_doc(организация):
    doc = Document()
    section = doc.sections[0]
    section.orientation = WD_ORIENT.LANDSCAPE
    section.page_width = Mm(297)
    section.page_height = Mm(210)
    section.left_margin = Mm(10)
    section.right_margin = Mm(10)
    section.top_margin = Mm(15)
    section.bottom_margin = Mm(15)

    org_paragraph = doc.add_paragraph()
    org_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = org_paragraph.add_run('Автономная некоммерческая организация\nдополнительного профессионального образования\n')
    run.font.name = 'Times New Roman'
    run.font.size = Pt(14)
    run = org_paragraph.add_run('«Сибирская академия профессионального обучения»')
    run.font.name = 'Times New Roman'
    run.font.size = Pt(14)
    run.bold = True

    heading = doc.add_paragraph("Ведомость выдачи документов от " + today_date())
    heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
    heading.runs[0].font.name = 'Times New Roman'
    heading.runs[0].font.size = Pt(14)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(f"Организация: {организация.Название} (ИНН: {организация.ИНН}, ОГРН: {организация.ОГРН})")
    run.font.name = 'Times New Roman'
    run.font.size = Pt(12)

    привязки = Человек_организация.objects.filter(Организация=организация).select_related('Слушатель')

    headers = ['ФИО слушателя', 'Должность', 'Номер бланка удостоверения (свидетельства)', 'Номер протокола',
               'Дата выдачи', 'Подпись']

    table = doc.add_table(rows=1, cols=len(headers))
    table.style = 'Table Grid'

    for i, text in enumerate(headers):
        paragraph = table.rows[0].cells[i].paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run = paragraph.add_run(text)
        run.font.name = 'Times New Roman'
        run.font.size = Pt(12)

    протокол = str(Протоколы.objects.last().id) if Протоколы.objects.exists() else '0'

    for привязка in привязки:
        row = table.add_row().cells
        values = [
            f"{привязка.Слушатель.Фамилия} {привязка.Слушатель.Имя} {привязка.Слушатель.Отчество or ''}",
            привязка.Должность, str(привязка.id), протокол, today_date(), ''
        ]
        for i, text in enumerate(values):
            cell = row[i]
            paragraph = cell.paragraphs[0]
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run = paragraph.add_run(text)
            run.font.name = 'Times New Roman'
            run.font.size = Pt(12)

    director = doc.add_paragraph("\nДиректор" + (' ' * 50) + "В.Н. Котлов")
    director.alignment = WD_ALIGN_PARAGRAPH.CENTER
    director.runs[0].font.name = 'Times New Roman'
    director.runs[0].font.size = Pt(14)
    return doc


def generate_certificates_zip(request):
    if request.method == "POST":
        body = json.loads(request.body)
        ids = body.get("ids", [])
        if not ids:
            return JsonResponse({"error": "Нет выбранных ID."}, status=400)

        организация = Организации.objects.filter(id__in=ids).first()
        сотрудники = Человек_организация.objects.filter(Организация=организация)
        if not сотрудники.exists():
            return JsonResponse({"error": "Нет сотрудников!"}, status=400)

        zip_buffer = BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            doc2 = generate_protocol_doc(организация)
            doc_bytes2 = BytesIO()
            doc2.save(doc_bytes2)
            zip_file.writestr(f"Протокол №{Протоколы.objects.last().id}.docx", doc_bytes2.getvalue())
            
            doc1 = generate_certificate_doc(организация)
            doc_bytes1 = BytesIO()
            doc1.save(doc_bytes1)
            zip_file.writestr("Удостоверения.docx", doc_bytes1.getvalue())
            
            doc3 = generate_vedomost_doc(организация)
            doc_bytes3 = BytesIO()
            doc3.save(doc_bytes3)
            zip_file.writestr(f"Ведомость выдачи сертификатов.docx", doc_bytes3.getvalue())

        zip_buffer.seek(0)
        response = HttpResponse(zip_buffer.read(), content_type='application/zip')
        response['Content-Disposition'] = 'attachment; filename=Документы_по_удостоверениям.zip'
        return response
    return JsonResponse({"error": "Метод не поддерживается."}, status=405)
