from django.urls import path
from . import views
from . import views_ia
from . import views_bfs
from . import views_genetico

urlpatterns = [
    path("", views.inicio, name="inicio"),

    path("empleados/", views.lista_empleados, name="empleados"),
    path(
        "empleados/<str:numero_empleado>/",
        views.detalle_empleado,
        name="detalle_empleado"
    ),

    path("cursos/", views.cursos, name="cursos"),
    path("capacitaciones/", views.capacitaciones, name="capacitaciones"),
    path("evaluaciones/", views.evaluaciones, name="evaluaciones"),
    path("configuracion/", views.configuracion, name="configuracion"),
    path("usuarios/", views.administracion_usuarios, name="administracion_usuarios"),

    path("analisis-ia/", views_ia.analisis_ia, name="analisis_ia"),

    path(
        "rutas-capacitacion/",
        views_bfs.rutas_capacitacion,
        name="rutas_capacitacion"
    ),

    path(
        "optimizacion-calendario/",
        views_genetico.optimizacion_calendario,
        name="optimizacion_calendario"
    ),
]