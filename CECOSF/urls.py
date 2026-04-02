"""
URL configuration for CECOSF project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from CMApps import views
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('admin/', admin.site.urls),
    path('home/', views.home, name='home'),
    path('quienes_somos/', views.QuienesSomos, name='quienes_somos'),
    path('iniciar_sesion/', views.IniciarSesion, name='iniciar_sesion'),
    path('registro/', views.Registro, name='registro'),
    path('olvidada/', views.ContrasenaOlvidada, name='olvidada'),
    path('verificacion/', views.verificacion, name='verificacion'),
    path('examenes/', views.lista_examenes, name='examenes'),
    path('nuestros_medicos/', views.nuestros_medicos, name='nuestros_medicos'),
    path('cerrar-sesion/', views.CerrarSesion, name='cerrar_sesion'),
    path('perfil/', views.perfil, name='perfil'),
    path('horas_disponibles/', views.ver_horas_medico, name='horas_disponibles'),
    path('agregar_hora/', views.agregar_hora_disponible, name='agregar_hora'),
    #############################################
    path('tomar_hora/', views.tomar_hora, name='tomar_hora'),
    path('obtener_horas_disponibles/', views.obtener_horas_disponibles, name='obtener_horas_disponibles'),
    path('verificar-correo/', views.verify_email, name='verify_email'),
    path('reenviar-codigo/', views.resend_code, name='resend_code'),
    path('cancel-verification/', views.cancel_verification, name='cancel_verification'),
    path('toggle-reminder/<str:tipo>/', views.toggle_reminder, name='toggle_reminder'),
    path('eliminar_hora/<int:hora_id>/', views.eliminar_hora, name='eliminar_hora'),
    path('cancel-reminder/<str:tipo>/', views.cancel_reminder, name='cancel_reminder'),
]
