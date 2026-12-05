"""
Валидаторы для российских идентификационных номеров.
"""

import re
from django.core.exceptions import ValidationError


def validate_snils(value):
    """
    Валидация СНИЛС по алгоритму контрольной суммы.
    Формат: XXX-XXX-XXX XX
    """
    if not value:
        return

    # Убираем дефисы для проверки
    clean_value = re.sub(r'[-\s]', '', str(value))

    if not re.fullmatch(r'\d{11}', clean_value):
        raise ValidationError(
            'СНИЛС должен состоять из 11 цифр (формат: XXX-XXX-XXX XX).'
        )

    # Проверка контрольной суммы
    snils_parts = [int(clean_value[i:i+3]) for i in range(0, 9, 3)]
    control_digit = int(clean_value[9:11])

    # Вычисляем контрольную сумму
    weighted_sum = 0
    for i, part in enumerate(snils_parts):
        weighted_sum += part * (9 - i)

    if weighted_sum == 0:
        calc_control = 0
    elif weighted_sum <= 100:
        calc_control = weighted_sum
    else:
        calc_control = weighted_sum % 101
        if calc_control == 100:
            calc_control = 0

    # Для последних двух СНИЛС (2018+) используется другая логика
    if control_digit == calc_control:
        return

    # Пробуем пересчитать с обратными коэффициентами (для новых СНИЛС)
    weighted_sum_rev = 0
    for i, part in enumerate(snils_parts):
        weighted_sum_rev += part * (i + 1)

    if weighted_sum_rev == 0:
        calc_control_rev = 0
    elif weighted_sum_rev <= 100:
        calc_control_rev = weighted_sum_rev
    else:
        calc_control_rev = weighted_sum_rev % 101
        if calc_control_rev == 100:
            calc_control_rev = 0

    if control_digit != calc_control_rev:
        raise ValidationError(
            'Неверная контрольная сумма СНИЛС. Проверьте правильность ввода.'
        )


def validate_inn(value, max_digits=12):
    """
    Валидация ИНН (10 или 12 цифр).
    """
    if not value:
        return

    clean_value = re.sub(r'[-\s]', '', str(value))
    length = len(clean_value)

    if length not in (10, 12):
        raise ValidationError(
            f'ИНН должен состоять из 10 цифр (для физлиц) или 12 цифр (для юрлиц).'
        )

    if not re.fullmatch(r'\d{10}', clean_value) and not re.fullmatch(r'\d{12}', clean_value):
        raise ValidationError('ИНН должен состоять только из цифр.')


def validate_ogrn(value):
    """
    Валидация ОГРН (13 цифр).
    """
    if not value:
        return

    clean_value = re.sub(r'[-\s]', '', str(value))

    if not re.fullmatch(r'\d{13}', clean_value):
        raise ValidationError('ОГРН должен состоять из 13 цифр.')


def validate_phone(value):
    """
    Валидация российского номера телефона.
    """
    if not value:
        return

    clean_value = re.sub(r'[-\s\(\)]', '', str(value))

    # Проверяем формат +7XXXXXXXXXX или 8XXXXXXXXXX
    if re.fullmatch(r'7\d{10}', clean_value) or re.fullmatch(r'8\d{10}', clean_value):
        return

    raise ValidationError(
        'Номер телефона должен быть в формате 7XXXXXXXXXX или +7XXXXXXXXXX.'
    )
