from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('catalogue/', views.catalogue, name='catalogue'),
    path('ajouter/<int:module_id>/', views.ajouter_module, name='ajouter_module'),
    path('retirer/<int:mc_id>/', views.retirer_module, name='retirer_module'),
    path('notes/<int:mc_id>/', views.saisir_notes, name='saisir_notes'),
]