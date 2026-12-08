from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from main.views import listeners, groups_courses, organisations, fias_search, diplomas
from main import views
from main.views_monolith import (
    import_groups_XLSX, import_courses_XLSX, 
    материалы_view, страны_view, 
    delete_material, delete_country,
    training_record, order, generate_certificates_zip,
    get_regions, get_districts, get_places, get_postcodes, get_streets
)

urlpatterns = [
    # Слушатели
    path('', listeners.слушатели_view, name='student_list'),
    path('delete_listener/<int:id>/', listeners.delete_listener, name='delete_listener'),
    path('export_listeners_XLSX/', listeners.export_listeners_XLSX, name='export_listeners_XLSX'),
    path('import_listeners_XLSX/', listeners.import_listeners_XLSX, name='import_listeners_XLSX'),
    path('search_listeners_ajax/', listeners.search_listeners_ajax, name='search_listeners_ajax'),
    
    # Организации
    path('organisations/', organisations.организации_view, name='organisation_list'),
    path('organisations/delete/<int:id>/', organisations.delete_organisation, name='delete_organisation'),
    path('organisations/linking/delete/<int:id>/', organisations.delete_org_linking, name='delete_org_linking'),
    path('organisations/export_XLSX/', organisations.export_organisations_XLSX, name='export_organisations_XLSX'),
    path('organisations/import_XLSX/', organisations.import_organisations_XLSX, name='import_organisations_XLSX'),
    
    # Группы и курсы
    path('groups/', groups_courses.группы_view, name='group_list'),
    path('groups/delete/<int:id>/', groups_courses.delete_group, name='delete_group'),
    path('groups/linking/delete/<int:id>/', groups_courses.delete_group_linking, name='delete_group_linking'),
    path('groups/export_XLSX/', groups_courses.export_groups_XLSX, name='export_groups_XLSX'),
    path('groups/import_XLSX/', import_groups_XLSX, name='import_groups_XLSX'),
    
    path('courses/', groups_courses.курсы_view, name='course_list'),
    path('courses/delete/<int:id>/', groups_courses.delete_course, name='delete_course'),
    path('courses/export_XLSX/', groups_courses.export_courses_XLSX, name='export_courses_XLSX'),
    path('courses/import_XLSX/', import_courses_XLSX, name='import_courses_XLSX'),
    
    # Материалы (старые views)
    path('materials/', материалы_view, name='material_list'),
    path('materials/delete/<int:id>/', delete_material, name='delete_material'),
    
    # Страны (старые views)
    path('countries/', страны_view, name='country_list'),
    path('countries/delete/<int:id>/', delete_country, name='delete_country'),
    
    # Документы
    path('training_record/', training_record, name='training_record'),
    path('order/', order, name='order'),
    path('generate_certificates_zip/', generate_certificates_zip, name='generate_certificates_zip'),
    
    # Адреса
    path('ajax/regions/', get_regions, name='get_regions'),
    path('ajax/districts/', get_districts, name='get_districts'),
    path('ajax/places/', get_places, name='get_places'),
    path('ajax/postcodes/', get_postcodes, name='get_postcodes'),
    path('ajax/streets/', get_streets, name='get_streets'),
    
    # ФИАС поиск адресов
    path('ajax/fias/search/', fias_search.search_fias_addresses, name='fias_search'),
    path('ajax/fias/hierarchy/', fias_search.get_fias_hierarchy, name='fias_hierarchy'),
    path('listener_addresses/', listeners.адреса_слушателей_view, name='listener_addresses'),
    path('organisation_addresses/', organisations.адреса_организаций_view, name='organisation_addresses'),
    path('listener_addresses/delete/<int:id>/', listeners.delete_listener_address, name='delete_listener_address'),
    path('organisation_addresses/delete/<int:id>/', organisations.delete_organisation_address, name='delete_organisation_address'),
    
    # Дипломы слушателей
    path('diplomas/', diplomas.дипломы_слушателей_view, name='diploma_list'),
    path('diplomas/delete/<int:id>/', diplomas.delete_diploma, name='delete_diploma'),
]

if settings.DEBUG:
    urlpatterns += static('/diplomas/', document_root='diplomas')
