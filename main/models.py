from django.db import models
from django.core.exceptions import ValidationError
from main.validators import validate_snils, validate_inn, validate_ogrn, validate_phone
from django.core.validators import RegexValidator
import re


class СНИЛСValidator:
    """Валидатор СНИЛС с алгоритмом контрольной суммы."""
    
    @staticmethod
    def validate(value):
        if not value:
            return
        
        clean_value = re.sub(r'[-\s]', '', str(value))
        
        if not re.fullmatch(r'\d{11}', clean_value):
            raise ValidationError('СНИЛС должен состоять из 11 цифр (формат: XXX-XXX-XXX XX).')
        
        # Проверка контрольной суммы
        snils_parts = [int(clean_value[i:i+3]) for i in range(0, 9, 3)]
        control_digit = int(clean_value[9:11])
        
        weighted_sum = sum(part * (9 - i) for i, part in enumerate(snils_parts))
        
        if weighted_sum == 0:
            calc_control = 0
        elif weighted_sum <= 100:
            calc_control = weighted_sum
        else:
            calc_control = weighted_sum % 101
            if calc_control == 100:
                calc_control = 0
        
        if control_digit == calc_control:
            return
        
        # Пробуем обратные коэффициенты
        weighted_sum_rev = sum(part * (i + 1) for i, part in enumerate(snils_parts))
        
        if weighted_sum_rev == 0:
            calc_control_rev = 0
        elif weighted_sum_rev <= 100:
            calc_control_rev = weighted_sum_rev
        else:
            calc_control_rev = weighted_sum_rev % 101
            if calc_control_rev == 100:
                calc_control_rev = 0
        
        if control_digit == calc_control_rev:
            return
        
        raise ValidationError('Неверная контрольная сумма СНИЛС.')


class Страны(models.Model):
    Название = models.CharField(max_length=100, unique=True)
    Краткое_название = models.CharField(max_length=50, unique=True)
    Телефонный_код = models.CharField(max_length=10)
    
    def __str__(self):
        return self.Название


class Регионы(models.Model):
    Название = models.CharField(max_length=100)
    Страна = models.ForeignKey(Страны, on_delete=models.CASCADE, null=False)
    Код_КЛАДР = models.CharField(max_length=50, default='')  # Код из КЛАДР
    
    def __str__(self):
        return f"{self.Название} ({self.Страна.Краткое_название})"


class Районы(models.Model):
    Название = models.CharField(max_length=100)
    Регион = models.ForeignKey(Регионы, on_delete=models.CASCADE, null=False)
    Код_КЛАДР = models.CharField(max_length=50, default='')  # Код из КЛАДР
    
    def __str__(self):
        return f"{self.Название} ({self.Регион.Название})"


class Населенные_пункты(models.Model):
    Название = models.CharField(max_length=100)
    Район = models.ForeignKey('Районы', on_delete=models.CASCADE, null=True, blank=True)
    Регион = models.ForeignKey(Регионы, on_delete=models.CASCADE, null=False)
    Код_КЛАДР = models.CharField(max_length=50, default='')  # Код из КЛАДР
    
    def __str__(self):
        return self.Название


class Почтовые_индексы(models.Model):
    Индекс = models.CharField(max_length=10)
    Населенный_пункт = models.ForeignKey(Населенные_пункты, on_delete=models.CASCADE, null=False)
    
    def __str__(self):
        return f"{self.Индекс} - {self.Населенный_пункт.Название}"


class Названия_улиц(models.Model):
    Название = models.CharField(max_length=100, unique=True)
    Код_КЛАДР = models.CharField(max_length=50, default='')  # Код из КЛАДР
    
    def __str__(self):
        return self.Название


class Улицы(models.Model):
    Название = models.ForeignKey(Названия_улиц, on_delete=models.CASCADE, null=False)
    Населенный_пункт = models.ForeignKey(Населенные_пункты, on_delete=models.CASCADE, null=True)
    
    def __str__(self):
        return f"{self.Название.Название}, {self.Населенный_пункт.Название if self.Населенный_пункт else 'Н/Д'}"


class Адреса(models.Model):
    улица = models.ForeignKey(Улицы, on_delete=models.CASCADE)
    Почтовый_индекс = models.ForeignKey(Почтовые_индексы, on_delete=models.CASCADE, null=True)
    Номер_дома = models.CharField(max_length=20)
    Корпус = models.CharField(max_length=10, blank=True, default='')
    Квартира = models.CharField(max_length=10, blank=True, default='')
    
    def full_address(self):
        улица = self.улица
        нп = улица.Населенный_пункт
        район = нп.Район if нп else None
        регион = нп.Регион if нп else (район.Регион if район else None)
        страна = регион.Страна if регион else None

        индекс = Почтовые_индексы.objects.filter(Населенный_пункт=нп).first() if нп else None
        индекс_str = индекс.Индекс if индекс else "—"

        район_str = район.Название if район else ""
        if len(район_str) > 1:
            район_str += ", "
        регион_str = регион.Название + ', ' if регион and регион.Название != нп.Название else "" if нп else ""
        страна_str = страна.Краткое_название if страна else ""

        return f"{индекс_str}, {страна_str}, {регион_str}{район_str}{нп.Название if нп else 'Н/Д'}, {улица.Название.Название} {self.Номер_дома}{self.Корпус + 'к' if self.Корпус else ''}{self.Квартира + 'кв' if self.Квартира else ''}"
    
    def __str__(self):
        return self.full_address()


class Пол(models.Model):
    Название = models.CharField(max_length=20, unique=True)
    
    def __str__(self):
        return self.Название


class Типы_курсов(models.Model):
    Название = models.CharField(max_length=10, unique=True)
    
    def __str__(self):
        return self.Название


class Типы_материалов(models.Model):
    Название = models.CharField(max_length=100, unique=True)
    
    def __str__(self):
        return self.Название


class Организации(models.Model):
    Название = models.CharField(max_length=255, null=False, default="")
    ИНН = models.CharField(max_length=12, blank=True, unique=True)
    ОГРН = models.CharField(max_length=13, blank=True, unique=True)
    Телефон = models.CharField(max_length=10, blank=True, null=True)
    Email = models.EmailField(blank=True, null=True)
    
    def __str__(self):
        return self.Название or "Без названия"


class Курсы(models.Model):
    Тип = models.ForeignKey(Типы_курсов, on_delete=models.CASCADE)
    Название = models.CharField(max_length=255)
    
    def __str__(self):
        return f"{self.Название} ({self.Тип.Название})"


class Группы(models.Model):
    Курс = models.ForeignKey(Курсы, on_delete=models.CASCADE)
    Дата_начала = models.DateField(blank=True, null=True)
    Дата_окончания = models.DateField(blank=True, null=True)
    
    def __str__(self):
        return f"Группа №{self.id} - {self.Курс.Название}"


class Слушатели(models.Model):
    Фамилия = models.CharField(max_length=100, null=False)
    Имя = models.CharField(max_length=100, null=False)
    Отчество = models.CharField(max_length=100, blank=True, null=True)
    Дата_рождения = models.DateField(null=True)
    Пол = models.ForeignKey(Пол, on_delete=models.SET_NULL, null=True)
    Серия_паспорта = models.CharField(max_length=10, blank=True, null=True)
    Номер_паспорта = models.CharField(max_length=20, blank=True, null=True)
    Гражданство = models.ForeignKey(Страны, on_delete=models.SET_NULL, null=True, related_name='гражданство')
    Номер_СНИЛС = models.CharField(max_length=14, blank=True, null=True, unique=True, help_text="Формат: XXX-XXX-XXX XX")
    ИНН = models.CharField(max_length=12, blank=True, null=True)
    Телефон = models.CharField(max_length=10, blank=True, null=True)
    Email = models.EmailField(blank=True, null=True)
    
    def clean(self):
        """Валидация СНИЛС при сохранении."""
        super().clean()
        if self.Номер_СНИЛС:
            try:
                СНИЛСValidator.validate(self.Номер_СНИЛС)
            except ValidationError as e:
                raise ValidationError({'Номер_СНИЛС': e.message})
    
    def __str__(self):
        return f"{self.Фамилия} {self.Имя} {self.Отчество or ''}"


class Статусы(models.Model):
    Название = models.CharField(max_length=50, null=False, default="", unique=True)
    
    def __str__(self):
        return self.Название


class Приказы(models.Model):
    Hash = models.IntegerField(null=True)
    Номер = models.CharField(max_length=50, blank=True, default='')
    Дата = models.DateField(blank=True, null=True)
    Тип = models.CharField(max_length=20, choices=[('зачисление', 'Зачисление'), ('отчисление', 'Отчисление')], blank=True, default='')
    
    def __str__(self):
        return f"Приказ #{self.id} ({self.Тип})"


class Протоколы(models.Model):
    Hash = models.IntegerField(null=True)
    Номер = models.CharField(max_length=50, blank=True, default='')
    Дата = models.DateField(blank=True, null=True)
    
    def __str__(self):
        return f"Протокол #{self.id}"


class Человек_группа(models.Model):
    Слушатель = models.ForeignKey(Слушатели, on_delete=models.CASCADE)
    Группа = models.ForeignKey(Группы, on_delete=models.CASCADE)
    Статус = models.ForeignKey(Статусы, on_delete=models.CASCADE, null=False, default="")
    Дата_зачисления = models.DateField(blank=True, null=True)
    Дата_отчисления = models.DateField(blank=True, null=True)
    Результат_теста = models.IntegerField(
        null=True,
        blank=True,
        help_text="Процент прохождения теста (0-100)"
    )
    
    def __str__(self):
        return f"{self.Слушатель} - {self.Группа}"


class Человек_организация(models.Model):
    Слушатель = models.ForeignKey(Слушатели, on_delete=models.CASCADE)
    Организация = models.ForeignKey(Организации, on_delete=models.CASCADE)
    Должность = models.CharField(max_length=255, blank=True, null=False, default="")
    Дата_приема = models.DateField(blank=True, null=True)
    Дата_увольнения = models.DateField(blank=True, null=True)
    
    def __str__(self):
        return f"{self.Слушатель} - {self.Организация}"


class Образование(models.Model):
    """Сведения об образовании слушателя."""
    СЛУЧАИ_ОБРАЗОВАНИЯ = [
        ('высшее', 'Высшее'),
        ('среднее_проф', 'Среднее профессиональное'),
        ('сп', 'Дополнительное профессиональное'),
        ('переподготовка', 'Переподготовка'),
        ('повышение', 'Повышение квалификации'),
    ]
    
    Слушатель = models.ForeignKey(Слушатели, on_delete=models.CASCADE, related_name='образование')
    Тип_образования = models.CharField(max_length=20, choices=СЛУЧАИ_ОБРАЗОВАНИЯ, default='сп')
    Учреждение = models.CharField(max_length=255, blank=True, default='')
    Год_окончания = models.IntegerField(blank=True, null=True, help_text="Год окончания")
    Номер_диплома = models.CharField(max_length=50, blank=True, default='')
    Описание_программы = models.TextField(blank=True, default='')
    Объем_часов = models.IntegerField(blank=True, null=True, help_text="Обучение в часах")
    Копия_диплома = models.FileField(
        upload_to='diplomas/%Y/%m/%d/',
        blank=True,
        null=True,
        help_text="Загрузите копию диплома или удостоверения (PDF, JPG, PNG)"
    )
    Дата_загрузки = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-Дата_загрузки']
        verbose_name = 'Образование'
        verbose_name_plural = 'Сведения об образовании'
    
    def __str__(self):
        return f"{self.Слушатель} - {self.Тип_образования} ({self.Год_окончания or 'Н/Д'})"
    
    @property
    def файл_диплома_url(self):
        if self.Копия_диплома:
            return self.Копия_диплома.url
        return None


class Материалы_курсов(models.Model):
    Курс = models.ForeignKey(Курсы, on_delete=models.CASCADE)
    Тип = models.ForeignKey(Типы_материалов, on_delete=models.CASCADE)
    Название = models.CharField(max_length=255, null=False, default="")
    Ссылка_на_материал = models.CharField(max_length=255, null=False, default="about:blank")
    
    def __str__(self):
        return self.Название


class Месяцы(models.Model):
    Название = models.CharField(max_length=8, unique=True)
    
    def __str__(self):
        return self.Название


class Адреса_организаций(models.Model):
    Организация = models.OneToOneField(Организации, on_delete=models.CASCADE)
    Адрес = models.OneToOneField(Адреса, on_delete=models.CASCADE)
    
    def __str__(self):
        return f"{self.Организация} - {self.Адрес.full_address()}"


class Дипломы_слушателей(models.Model):
    """Дипломы слушателей - связь один-к-одному."""
    СЛУЧАИ_ОБРАЗОВАНИЯ = [
        ('высшее', 'Высшее'),
        ('среднее_проф', 'Среднее профессиональное'),
    ]
    
    Слушатель = models.OneToOneField(Слушатели, on_delete=models.CASCADE, related_name='диплом')
    Тип_образования = models.CharField(
        max_length=20,
        choices=СЛУЧАИ_ОБРАЗОВАНИЯ,
        default='среднее_проф'
    )
    Серия_диплома = models.CharField(max_length=50, blank=True, default='')
    Номер_диплома = models.CharField(max_length=50, blank=True, default='')
    Образовательная_организация = models.CharField(max_length=255, blank=True, default='')
    Год_окончания = models.IntegerField(blank=True, null=True, help_text="Год окончания обучения")
    
    class Meta:
        verbose_name = 'Диплом'
        verbose_name_plural = 'Дипломы слушателей'
    
    def __str__(self):
        return f"{self.Слушатель} - {self.Тип_образования} ({self.Год_окончания or 'Н/Д'})"

class Адреса_слушателей(models.Model):
    Слушатель = models.OneToOneField(Слушатели, on_delete=models.CASCADE)
    Адрес = models.OneToOneField(Адреса, on_delete=models.CASCADE)
    
    def __str__(self):
        return f"{self.Слушатель} - {self.Адрес.full_address()}"


ROLE_CHOICES = [
    ('admin', 'Администратор'),
    ('methodist', 'Методист'),
]

STATUS_CHOICES = [
    ('pending', 'Ожидает подтверждения'),
    ('approved', 'Подтверждён'),
    ('rejected', 'Отклонён'),
]


class Профиль_пользователя(models.Model):
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='listener')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='approved')
    group = models.ForeignKey('Группы', on_delete=models.SET_NULL, null=True, blank=True, related_name='listeners')
    
    class Meta:
        verbose_name = 'Профиль пользователя'
        verbose_name_plural = 'Профили пользователей'
    
    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"
    
    @property
    def is_admin(self):
        return self.role == 'admin'
    
    @property
    def is_methodist(self):
        return self.role == 'methodist'
    

    
    @property
    def is_approved(self):
        return self.status == 'approved'
