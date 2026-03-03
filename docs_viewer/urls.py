from django.urls import path
from . import views

app_name = 'docs_viewer'

urlpatterns = [
    path('', views.doc_list, name='list'),
    path('<path:doc_path>/', views.doc_render, name='render'),
]
