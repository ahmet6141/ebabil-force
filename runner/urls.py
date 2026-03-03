from django.urls import path
from . import views

app_name = 'runner'

urlpatterns = [
    # Wizard configure (4-step)
    path('configure/', views.configure, name='configure'),
    path('launch/', views.launch, name='launch'),
    path('status/<int:run_id>/', views.status, name='status'),
    path('cancel/<int:run_id>/', views.cancel, name='cancel'),
    path('history/', views.history, name='history'),

    # New pages
    path('scenarios/', views.scenarios, name='scenarios'),
    path('training/', views.training, name='training'),
    path('datasets/', views.datasets, name='datasets'),
    path('progress/', views.progress, name='progress'),
    path('updatelog/', views.updatelog, name='updatelog'),

    # JSON APIs
    path('api/metrics/<int:run_id>/', views.api_metrics, name='api_metrics'),
    path('api/scenarios/', views.api_scenarios, name='api_scenarios'),
    path('api/scenarios/<int:scenario_id>/', views.api_scenario_detail, name='api_scenario_detail'),
    path('api/presets/', views.api_presets, name='api_presets'),
]
