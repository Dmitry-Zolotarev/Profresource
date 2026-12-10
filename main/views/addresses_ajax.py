"""
AJAX views для получения адресов (регионы, районы, населенные пункты, почтовые индексы, улицы).
"""

from django.http import JsonResponse
from django.db.models import Q

from ..models import (
    Регионы, Районы, Населенные_пункты,
    Почтовые_индексы, Улицы
)


def get_regions(request):
    """Получение регионов по стране."""
    страна_id = request.GET.get('Страна')
    регионы = Регионы.objects.filter(Страна_id=страна_id).order_by('Название')
    return JsonResponse(list(регионы.values('id', 'Название')), safe=False)


def get_districts(request):
    """Получение районов по региону."""
    region_id = request.GET.get('region_id')
    if region_id:
        районы = Районы.objects.filter(Регион_id=region_id).order_by('Название')
    else:
        районы = Районы.objects.all().order_by('Название')
    return JsonResponse(list(районы.values('id', 'Название')), safe=False)


def get_places(request):
    """Получение населенных пунктов по региону/району."""
    region_id = request.GET.get('region_id')
    district_id = request.GET.get('district_id')
    
    if district_id and district_id != 'null':
        places = Населенные_пункты.objects.filter(Район_id=district_id)
    elif region_id:
        places = Населенные_пункты.objects.filter(
            Q(Регион_id=region_id) |
            Q(Район__Регион_id=region_id)
        )
    else:
        places = Населенные_пункты.objects.all()
    
    places = places.order_by('Название')
    return JsonResponse(list(places.values('id', 'Название')), safe=False)


def get_postcodes(request):
    """Получение почтовых индексов по населенному пункту."""
    place_id = request.GET.get('place_id')
    postcodes = Почтовые_индексы.objects.filter(Населенный_пункт_id=place_id).order_by('Индекс')
    return JsonResponse(list(postcodes.values('id', 'Индекс')), safe=False)


def get_streets(request):
    """Получение улиц по населенному пункту."""
    place_id = request.GET.get('place_id')
    улицы = Улицы.objects.filter(Населенный_пункт_id=place_id).select_related('Название').order_by('Название__Название')
    result = [{'id': улица.id, 'Название': улица.Название.Название} for улица in улицы]
    return JsonResponse(result, safe=False)
