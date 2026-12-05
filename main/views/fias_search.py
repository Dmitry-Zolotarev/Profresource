"""
AJAX endpoints для поиска адресов через API ФИАС.
"""

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from django.db.models import Q
import requests
import logging

from main.models import Регионы, Районы, Населенные_пункты, Почтовые_индексы, Улицы, Названия_улиц

logger = logging.getLogger(__name__)

# API ФИАС (публичный)
FIAS_API_BASE = "https://fias.nalog.ru:8099"


@require_GET
def search_fias_addresses(request):
    """
    Поиск адресов через API ФИАС.
    GET /ajax/fias/search/?q=москва&type=region
    types: region, district, place, street
    """
    query = request.GET.get('q', '').strip()
    search_type = request.GET.get('type', 'place')
    
    if len(query) < 2:
        return JsonResponse([], safe=False)
    
    local_results = _search_local(query, search_type)
    if local_results:
        return JsonResponse(local_results[:20], safe=False)
    
    fias_results = _search_fias_api(query, search_type)
    if fias_results:
        return JsonResponse(fias_results[:20], safe=False)
    
    fallback = _search_fallback(query, search_type)
    return JsonResponse(fallback[:20], safe=False)


def _search_local(query, search_type):
    """Поиск в локальной базе."""
    results = []
    query_lower = query.lower()
    
    if search_type == 'region':
        qs = Регионы.objects.filter(Название__icontains=query)[:20]
        for obj in qs:
            results.append({
                'id': obj.id,
                'name': obj.Название,
                'kladr': obj.Код_КЛАДР,
                'type': 'region'
            })
    
    elif search_type == 'district':
        qs = Районы.objects.filter(Название__icontains=query)[:20]
        for obj in qs:
            results.append({
                'id': obj.id,
                'name': obj.Название,
                'kladr': obj.Код_КЛАДР,
                'type': 'district'
            })
    
    elif search_type == 'place':
        qs = Населенные_пункты.objects.filter(Название__icontains=query)[:20]
        for obj in qs:
            region_name = obj.Регион.Название if obj.Регион else ''
            results.append({
                'id': obj.id,
                'name': f"{region_name}, {obj.Название}",
                'kladr': obj.Код_КЛАДР,
                'type': 'place'
            })
    
    elif search_type == 'street':
        qs = Названия_улиц.objects.filter(Название__icontains=query)[:20]
        for obj in qs:
            results.append({
                'id': obj.id,
                'name': obj.Название,
                'kladr': obj.Код_КЛАДР,
                'type': 'street'
            })
    
    return results


def _search_fias_api(query, search_type):
    """Поиск через API ФИАС."""
    try:
        url = f"{FIAS_API_BASE}/SearchByName"
        params = {'name': query}
        
        response = requests.get(url, params=params, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            results = []
            
            for item in data.get('result', [])[:20]:
                name = item.get('name', '')
                if name and query.lower() in name.lower():
                    results.append({
                        'id': item.get('guid', ''),
                        'name': name,
                        'kladr': item.get('code', ''),
                        'type': search_type,
                        'fias': True
                    })
            
            return results
            
    except Exception as e:
        logger.warning(f"ФИАС API error: {e}")
    
    return []


def _search_fallback(query, search_type):
    """Простой fallback — поиск по подстроке."""
    results = []
    query_lower = query.lower()
    
    if search_type == 'region':
        qs = Регионы.objects.filter(Название__icontains=query)[:20]
        for obj in qs:
            results.append({'id': obj.id, 'name': obj.Название})
    
    elif search_type == 'place':
        qs = Населенные_пункты.objects.filter(Название__icontains=query)[:20]
        for obj in qs:
            results.append({'id': obj.id, 'name': obj.Название})
    
    elif search_type == 'street':
        qs = Названия_улиц.objects.filter(Название__icontains=query)[:20]
        for obj in qs:
            results.append({'id': obj.id, 'name': obj.Название})
    
    return results


@require_GET
def get_fias_hierarchy(request):
    """
    Получение иерархии адресов из ФИАС.
    GET /ajax/fias/hierarchy/?q=москва
    Возвращает: регион -> район -> населённый пункт -> улицы
    """
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'error': 'Минимум 2 символа'}, status=400)
    
    local_result = _get_local_hierarchy(query)
    if local_result:
        return JsonResponse(local_result)
    
    fias_result = _get_fias_hierarchy(query)
    if fias_result:
        return JsonResponse(fias_result)
    
    return JsonResponse({'error': 'Не найдено'})


def _get_local_hierarchy(query):
    """Получение иерархии из локальной базы."""
    region = Регионы.objects.filter(Название__icontains=query).first()
    if not region:
        return None
    
    result = {
        'region': {
            'id': region.id,
            'name': region.Название,
            'kladr': region.Код_КЛАДР
        },
        'districts': [],
        'places': [],
        'streets': []
    }
    
    for district in Районы.objects.filter(Регион=region)[:10]:
        result['districts'].append({
            'id': district.id,
            'name': district.Название,
            'kladr': district.Код_КЛАДР
        })
    
    for place in Населенные_пункты.objects.filter(Регион=region)[:20]:
        indexes = Почтовые_индексы.objects.filter(Населенный_пункт=place).values_list('Индекс', flat=True)
        result['places'].append({
            'id': place.id,
            'name': place.Название,
            'kladr': place.Код_КЛАДР,
            'indexes': list(indexes)[:5]
        })
    
    for street in Улицы.objects.filter(Населенный_пункт__Регион=region)[:20]:
        result['streets'].append({
            'id': street.id,
            'name': street.Название.Название,
            'kladr': street.Название.Код_КЛАДР
        })
    
    return result


def _get_fias_hierarchy(query):
    """Получение иерархии из ФИАС API."""
    try:
        url = f"{FIAS_API_BASE}/SearchByName"
        params = {'name': query}
        
        response = requests.get(url, params=params, timeout=5)
        
        if response.status_code == 200:
            data = response.json()
            return {'fias': True, 'query': query}
            
    except Exception as e:
        logger.warning(f"ФИАС API hierarchy error: {e}")
    
    return None


@require_GET
def get_regions(request):
    страна_id = request.GET.get('Страна')
    регионы = Регионы.objects.filter(Страна_id=страна_id).order_by('Название')
    return JsonResponse(list(регионы.values('id', 'Название')), safe=False)


@require_GET
def get_districts(request):
    region_id = request.GET.get('region_id')
    if region_id:
        районы = Районы.objects.filter(Регион_id=region_id).order_by('Название')
    else:
        районы = Районы.objects.all().order_by('Название')
    return JsonResponse(list(районы.values('id', 'Название')), safe=False)


@require_GET
def get_places(request):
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


@require_GET
def get_postcodes(request):
    place_id = request.GET.get('place_id')
    postcodes = Почтовые_индексы.objects.filter(Населенный_пункт_id=place_id).order_by('Индекс')
    return JsonResponse(list(postcodes.values('id', 'Индекс')), safe=False)


@require_GET
def get_streets(request):
    place_id = request.GET.get('place_id')
    улицы = Улицы.objects.filter(Населенный_пункт_id=place_id).select_related('Название').order_by('Название__Название')
    result = [{'id': улица.id, 'Название': улица.Название.Название} for улица in улицы]
    return JsonResponse(result, safe=False)
