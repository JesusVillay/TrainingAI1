
from django.urls import path
from . import views

urlpatterns = [
    path(
        "login/",
        views.iniciar_sesion,
        name="iniciar_sesion"
    ),

    path(
        "logout/",
        views.cerrar_sesion,
        name="cerrar_sesion"
    ),

    path(
        "mi-panel/",
        views.panel_usuario,
        name="panel_usuario"
    ),

    path(
        "cambiar-password/",
        views.cambiar_password,
        name="cambiar_password"
    ),
]
