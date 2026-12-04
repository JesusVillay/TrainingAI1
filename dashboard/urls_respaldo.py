
from django.urls import path
from . import views

urlpatterns = [
    path("", views.inicio, name="inicio"),

    path(
        "empleados/",
        views.lista_empleados,
        name="empleados"
    ),

    path(
        "empleados/<str:numero_empleado>/",
        views.detalle_empleado,
        name="detalle_empleado"
    ),

    path(
        "cursos/",
        views.cursos,
        name="cursos"
    ),
]
