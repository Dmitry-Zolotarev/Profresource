"""
Формы Django для проекта.
"""

from django import forms
from django.core.exceptions import ValidationError
from .models import (
    Слушатели, Пол, Группы, Курсы, Типы_курсов,
    Материалы_курсов, Типы_материалов,
    Организации, Человек_группа, Человек_организация,
    Статусы, Образование, Адреса_слушателей, Адреса_организаций
)
from main.validators import validate_snils


class СлушательForm(forms.ModelForm):
    """Форма для добавления/редактирования слушателя."""
    
    Фамилия = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите фамилию'
        })
    )
    Имя = forms.CharField(
        max_length=100,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите имя'
        })
    )
    Отчество = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Введите отчество'
        })
    )
    Дата_рождения = forms.DateField(
        widget=forms.DateInput(attrs={
            'class': 'form-control',
            'type': 'date'
        })
    )
    Серия_паспорта = forms.CharField(
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Серия паспорта',
            'pattern': '\\d{4}',
            'title': 'Серия паспорта должна состоять из 4 цифр'
        })
    )
    Номер_паспорта = forms.CharField(
        max_length=20,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Номер паспорта',
            'pattern': '\\d{6}',
            'title': 'Номер паспорта должен состоять из 6 цифр'
        })
    )
    ИНН = forms.CharField(
        max_length=12,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'ИНН',
            'pattern': '\\d{12}',
            'title': 'ИНН должен состоять из 12 цифр'
        })
    )
    Номер_СНИЛС = forms.CharField(
        max_length=14,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'XXX-XXX-XXX XX',
            'pattern': '\\d{3}-\\d{3}-\\d{3} \\d{2}',
            'title': 'Формат: XXX-XXX-XXX XX'
        })
    )
    Телефон = forms.CharField(
        max_length=10,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Номер телефона (10 цифр)',
            'pattern': '\\d{10}',
            'title': 'Телефон должен состоять из 10 цифр'
        })
    )
    Email = forms.EmailField(
        required=False,
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'email@example.com'
        })
    )
    
    class Meta:
        model = Слушатели
        fields = [
            'Фамилия', 'Имя', 'Отчество', 'Дата_рождения', 'Пол',
            'Серия_паспорта', 'Номер_паспорта', 'Гражданство',
            'Номер_СНИЛС', 'ИНН', 'Телефон', 'Email'
        ]
        widgets = {
            'Пол': forms.Select(attrs={'class': 'form-control'}),
            'Гражданство': forms.Select(attrs={'class': 'form-control'}),
        }
    
    def clean_Номер_СНИЛС(self):
        """Валидация формата и контрольной суммы СНИЛС."""
        snils = self.cleaned_data.get('Номер_СНИЛС')
        if snils:
            try:
                validate_snils(snils)
            except ValidationError as e:
                raise ValidationError(e.message)
        return snils

    def clean(self):
        cleaned_data = super().clean()
        
        # Проверка паспорта только для граждан РФ
        гражданство = cleaned_data.get('Гражданство')
        серия = cleaned_data.get('Серия_паспорта')
        номер = cleaned_data.get('Номер_паспорта')
        
        if гражданство and (серия or номер):
            # Предположим, что РФ имеет id=1 (нужно настроить под вашу БД)
            if гражданство.id == 1:
                if not серия or not номер:
                    raise forms.ValidationError("Для граждан РФ обязательны серия и номер паспорта")
                import re
                if not re.fullmatch(r'\d{4}', серия):
                    raise forms.ValidationError("Серия паспорта РФ должна состоять из 4 цифр")
                if not re.fullmatch(r'\d{6}', номер):
                    raise forms.ValidationError("Номер паспорта РФ должен состоять из 6 цифр")
        
        # Проверка ИНН
        инн = cleaned_data.get('ИНН')
        if инн and not инн.isdigit():
            raise forms.ValidationError("ИНН должен состоять только из цифр")
        
        return cleaned_data


class СлушательSearchForm(forms.Form):
    """Форма поиска слушателей с автозаполнением."""
    search = forms.CharField(
        max_length=200,
        required=False,
        widget=forms.TextInput(attrs={
            'class': 'form-control search-input',
            'placeholder': 'Начните вводить ФИО или ИНН...',
            'autocomplete': 'off'
        })
    )


class КурсForm(forms.ModelForm):
    """Форма для добавления/редактирования курса."""
    
    class Meta:
        model = Курсы
        fields = ['Название', 'Тип']
        widgets = {
            'Название': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название курса'}),
            'Тип': forms.Select(attrs={'class': 'form-control'}),
        }


class ОрганизацияForm(forms.ModelForm):
    """Форма для добавления/редактирования организации."""
    
    class Meta:
        model = Организации
        fields = ['Название', 'ИНН', 'ОГРН', 'Телефон', 'Email']
        widgets = {
            'Название': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название организации'}),
            'ИНН': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ИНН (10 цифр)',
                'pattern': '\\d{10}',
                'title': 'ИНН должен состоять из 10 цифр'
            }),
            'ОГРН': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'ОГРН (13 цифр)',
                'pattern': '\\d{13}',
                'title': 'ОГРН должен состоять из 13 цифр'
            }),
            'Телефон': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Телефон (10 цифр)',
                'pattern': '\\d{10}',
                'title': 'Телефон должен состоять из 10 цифр'
            }),
            'Email': forms.EmailInput(attrs={'class': 'form-control', 'placeholder': 'email@example.com'}),
        }


class ГруппаForm(forms.ModelForm):
    """Форма для добавления группы."""
    
    class Meta:
        model = Группы
        fields = ['Курс', 'Дата_начала', 'Дата_окончания']
        widgets = {
            'Курс': forms.Select(attrs={'class': 'form-control'}),
            'Дата_начала': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
            'Дата_окончания': forms.DateInput(attrs={'class': 'form-control', 'type': 'date'}),
        }


class ОбразованиеForm(forms.ModelForm):
    """Форма для добавления сведений об образовании."""
    
    class Meta:
        model = Образование
        fields = [
            'Тип_образования', 'Учреждение', 'Год_окончания',
            'Номер_диплома', 'Описание_программы', 'Объем_часов', 'Копия_диплома'
        ]
        widgets = {
            'Тип_образования': forms.Select(attrs={'class': 'form-control'}),
            'Учреждение': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Название учреждения'}),
            'Год_окончания': forms.NumberInput(attrs={'class': 'form-control', 'min': '1900', 'max': '2099'}),
            'Номер_диплома': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Номер диплома'}),
            'Описание_программы': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': '3',
                'placeholder': 'Описание образовательной программы'
            }),
            'Объем_часов': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Объем в часах'}),
            'Копия_диплома': forms.ClearableFileInput(attrs={'class': 'form-control'}),
        }


class SearchSelectWidget(forms.Select):
    """
    Кастомный виджет поиска с автозаполнением для больших списков.
    """
    template_name = 'main/widgets/search_select.html'
    
    def get_context(self, name, value, attrs):
        context = super().get_context(name, value, attrs)
        context['widget'].update({
            'search_url': self.attrs.get('search_url', ''),
            'placeholder': self.attrs.get('placeholder', 'Начните вводить...'),
        })
        return context
