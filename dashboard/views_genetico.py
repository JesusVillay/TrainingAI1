
import re

from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

from services.mongodb.database import obtener_base_datos
from dashboard.algoritmo_genetico import optimizar_calendario


ESTADOS_PENDIENTES = {
    "pendiente",
    "en_progreso",
    "vencida",
}


def obtener_nombre_empleado(empleado):
    """Obtiene el nombre del empleado."""

    nombre = str(empleado.get("nombre", "") or "").strip()
    apellido = str(empleado.get("apellido", "") or "").strip()

    nombre_completo = f"{nombre} {apellido}".strip()

    return nombre_completo or empleado.get(
        "numero_empleado",
        "Empleado sin nombre"
    )


def convertir_horas(valor, predeterminado=8):
    """Valida la capacidad semanal."""

    try:
        horas = float(valor)
    except (TypeError, ValueError):
        return predeterminado

    if horas < 1:
        return predeterminado

    if horas > 40:
        return 40

    return round(horas, 2)


@staff_member_required(login_url="iniciar_sesion")
def optimizacion_calendario(request):

    db = obtener_base_datos()

    # ---------------------------------------------------------
    # 1. Parámetros de búsqueda y configuración
    # ---------------------------------------------------------

    busqueda = request.GET.get("q", "").strip()
    empleado_id = request.GET.get("empleado", "").strip()

    horas_semanales = convertir_horas(
        request.GET.get("horas_semanales", 8)
    )

    empleados = []
    pagina_empleados = None

    # ---------------------------------------------------------
    # 2. Búsqueda de empleados
    # ---------------------------------------------------------

    if busqueda:

        expresion = re.escape(busqueda)

        filtro = {
            "$or": [
                {
                    "numero_empleado": {
                        "$regex": expresion,
                        "$options": "i"
                    }
                },
                {
                    "nombre": {
                        "$regex": expresion,
                        "$options": "i"
                    }
                },
                {
                    "apellido": {
                        "$regex": expresion,
                        "$options": "i"
                    }
                },
                {
                    "departamento": {
                        "$regex": expresion,
                        "$options": "i"
                    }
                },
            ]
        }

        empleados = list(
            db.empleados.find(
                filtro,
                {
                    "_id": 0,
                    "numero_empleado": 1,
                    "nombre": 1,
                    "apellido": 1,
                    "departamento": 1,
                    "puesto": 1,
                }
            ).sort(
                "nombre", 1
            ).limit(500)
        )

        paginador = Paginator(empleados, 20)

        numero_pagina = request.GET.get("pagina", 1)

        try:
            pagina_empleados = paginador.page(numero_pagina)

        except PageNotAnInteger:
            pagina_empleados = paginador.page(1)

        except EmptyPage:
            pagina_empleados = paginador.page(
                paginador.num_pages
            )

    # ---------------------------------------------------------
    # 3. Datos iniciales de la pantalla
    # ---------------------------------------------------------

    contexto = {
        "busqueda": busqueda,
        "empleados": pagina_empleados,
        "empleado_seleccionado": None,
        "empleado_id": empleado_id,
        "empleado_nombre": "",
        "empleado_departamento": "",
        "horas_semanales": horas_semanales,
        "resultado": None,
        "calendario_inicial": [],
        "calendario_optimizado": [],
        "mensaje_error": "",
        "advertencias": [],
        "total_asignaciones": 0,
        "total_pendientes": 0,
        "total_completadas": 0,
    }

    # ---------------------------------------------------------
    # 4. Consultar empleado seleccionado
    # ---------------------------------------------------------

    if empleado_id:

        empleado = db.empleados.find_one(
            {
                "numero_empleado": empleado_id
            },
            {
                "_id": 0
            }
        )

        if not empleado:

            contexto["mensaje_error"] = (
                "No se encontró el empleado seleccionado."
            )

            return render(
                request,
                "dashboard/optimizacion_calendario.html",
                contexto
            )

        contexto["empleado_seleccionado"] = empleado
        contexto["empleado_nombre"] = obtener_nombre_empleado(
            empleado
        )
        contexto["empleado_departamento"] = empleado.get(
            "departamento",
            "Sin departamento"
        )

        # -----------------------------------------------------
        # 5. Obtener asignaciones del empleado
        # -----------------------------------------------------

        asignaciones = list(
            db.capacitaciones.find(
                {
                    "empleado_id": empleado_id
                },
                {
                    "_id": 0
                }
            )
        )

        contexto["total_asignaciones"] = len(asignaciones)

        contexto["total_pendientes"] = sum(
            1
            for asignacion in asignaciones
            if str(
                asignacion.get("estado", "")
            ).lower() in ESTADOS_PENDIENTES
        )

        contexto["total_completadas"] = sum(
            1
            for asignacion in asignaciones
            if str(
                asignacion.get("estado", "")
            ).lower() == "completada"
        )

        # -----------------------------------------------------
        # 6. Obtener catálogo de cursos activos
        # -----------------------------------------------------

        cursos = list(
            db.cursos.find(
                {
                    "estado": "activo"
                },
                {
                    "_id": 0
                }
            )
        )

        # -----------------------------------------------------
        # 7. Generar calendario
        # -----------------------------------------------------

        if not asignaciones:

            contexto["mensaje_error"] = (
                "El empleado no cuenta con asignaciones "
                "de capacitación registradas."
            )

        elif not cursos:

            contexto["mensaje_error"] = (
                "No se encontraron cursos activos "
                "para generar la planificación."
            )

        else:

            resultado = optimizar_calendario(
                cursos,
                asignaciones,
                horas_semanales=horas_semanales
            )

            contexto["resultado"] = resultado

            contexto["advertencias"] = resultado.get(
                "advertencias",
                []
            )

            if resultado.get("exito"):

                contexto["calendario_inicial"] = resultado.get(
                    "calendario_inicial",
                    []
                )

                contexto["calendario_optimizado"] = resultado.get(
                    "calendario_optimizado",
                    []
                )

            else:

                contexto["mensaje_error"] = resultado.get(
                    "mensaje",
                    "No fue posible generar el calendario."
                )

    return render(
        request,
        "dashboard/optimizacion_calendario.html",
        contexto
    )
