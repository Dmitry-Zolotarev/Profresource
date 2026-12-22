from django.conf import settings
from django.conf.urls.static import static
from django.urls import path
from main.views import listeners, groups_courses, organisations, fias_search, diplomas, documents, addresses_ajax, auth_views

urlpatterns = [
    # Аутентификация
    path('login/', auth_views.login_view, name='login'),
    path('logout/', auth_views.logout_view, name='logout'),
    path('register/', auth_views.register_view, name='register'),
    path('profile/', auth_views.edit_profile_view, name='edit_profile'),
    
    # Управление пользователями
    path('admin/users/', auth_views.admin_users_view, name='admin_users'),
    path('admin/users/create/', auth_views.create_user_view, name='create_user'),
    path('admin/users/delete/<int:id>/', auth_views.delete_user_view, name='delete_user'),
    
    # Слушатели
    path('', listeners.слушатели_view, name='student_list'),
    path('delete_listener/<int:id>/', listeners.delete_listener, name='delete_listener'),
    path('export_listeners_XLSX/', listeners.export_listeners_XLSX, name='export_listeners_XLSX'),
    path('listener_addresses/export_XLSX/', listeners.export_listener_addresses_XLSX, name='export_listener_addresses_XLSX'),
    path('search_listeners_ajax/', listeners.search_listeners_ajax, name='search_listeners_ajax'),
    
    # Организации
    path('organisations/', organisations.организации_view, name='organisation_list'),
    path('organisations/delete/<int:id>/', organisations.delete_organisation, name='delete_organisation'),
    path('organisations/linking/delete/<int:id>/', organisations.delete_org_linking, name='delete_org_linking'),
    path('organisations/export_XLSX/', organisations.export_organisations_XLSX, name='export_organisations_XLSX'),
    path('organisation_addresses/export_XLSX/', organisations.export_organisation_addresses_XLSX, name='export_organisation_addresses_XLSX'),
    
    # Группы и курсы
    path('groups/', groups_courses.группы_view, name='group_list'),
    path('groups/delete/<int:id>/', groups_courses.delete_group, name='delete_group'),
    path('groups/linking/delete/<int:id>/', groups_courses.delete_group_linking, name='delete_group_linking'),
    path('groups/export_XLSX/', groups_courses.export_groups_XLSX, name='export_groups_XLSX'),
    path('groups/save_test_result/', groups_courses.save_test_result, name='save_test_result'),
    path('groups/generate_training_record/', groups_courses.generate_training_record, name='generate_training_record'),
    
    path('courses/', groups_courses.курсы_view, name='course_list'),
    path('courses/delete/<int:id>/', groups_courses.delete_course, name='delete_course'),
    path('courses/export_XLSX/', groups_courses.export_courses_XLSX, name='export_courses_XLSX'),
    
    # Документы
    path('order/', documents.order, name='order'),
    path('generate_certificates_zip/', documents.generate_certificates_zip, name='generate_certificates_zip'),
    
    # ФИАС поиск адресов
    path('ajax/fias/search/', fias_search.search_fias_addresses, name='fias_search'),
    path('ajax/fias/hierarchy/', fias_search.get_fias_hierarchy, name='fias_hierarchy'),
    
    # AJAX адреса
    path('ajax/regions/', addresses_ajax.get_regions, name='get_regions'),
    path('ajax/districts/', addresses_ajax.get_districts, name='get_districts'),
    path('ajax/places/', addresses_ajax.get_places, name='get_places'),
    path('ajax/postcodes/', addresses_ajax.get_postcodes, name='get_postcodes'),
    path('ajax/streets/', addresses_ajax.get_streets, name='get_streets'),
    path('listener_addresses/', listeners.адреса_слушателей_view, name='listener_addresses'),
    path('organisation_addresses/', organisations.адреса_организаций_view, name='organisation_addresses'),
    path('listener_addresses/delete/<int:id>/', listeners.delete_listener_address, name='delete_listener_address'),
    path('organisation_addresses/delete/<int:id>/', organisations.delete_organisation_address, name='delete_organisation_address'),
    
    # Дипломы слушателей
    path('diplomas/', diplomas.дипломы_слушателей_view, name='diploma_list'),
    path('diplomas/export_XLSX/', diplomas.export_diplomas_XLSX, name='export_diplomas_XLSX'),
    path('diplomas/delete/<int:id>/', diplomas.delete_diploma, name='delete_diploma'),
    
    # Мои данные (удалено - роль listener убрана)
]

if settings.DEBUG:
    urlpatterns += static('/diplomas/', document_root='diplomas')
