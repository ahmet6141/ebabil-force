from django.urls import path
from . import views

app_name = 'catalog'
urlpatterns = [
    path('overview/', views.overview, name='overview'),
    path('phases/', views.phase_list, name='phases'),
    path('phases/<int:number>/', views.phase_detail, name='phase_detail'),
    path('modules/', views.module_list, name='modules'),
    path('modules/<int:pk>/', views.module_detail, name='module_detail'),
    path('constraints/', views.constraint_list, name='constraints'),
    path('constraints/map/', views.constraint_map, name='constraint_map'),
    path('variables/', views.variable_list, name='variables'),
    path('tech/', views.tech_stack, name='tech'),
    path('constants/', views.constants_list, name='constants'),
    path('data-models/', views.data_models, name='data_models'),
    path('pipeline/', views.pipeline_flow, name='pipeline'),
    path('architecture/', views.architecture, name='architecture'),
    path('f22/', views.f22_comparison, name='f22'),
]
