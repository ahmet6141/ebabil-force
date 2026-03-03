from django.urls import path
from . import views

app_name = 'setup_env'

urlpatterns = [
    path('check/', views.env_check, name='check'),
    path('gpu/', views.gpu_status, name='gpu'),
    path('tests/', views.test_status, name='tests'),
    path('install/', views.install_deps, name='install'),
]
