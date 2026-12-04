
import re

from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator, EmptyPage, PageNotAnInteger

from services.mongodb.database import obtener_base_datos
from dashboard.bfs import buscar_ruta_capacitacion
from dashboard.astar import buscar_ruta_optima


# Clasificación propuesta de categorías según el departamento.
# Esta relación se utiliza para organizar las propuestas de capacitación.
DEPARTAMENTOS_CATEGORIAS = {
    "Administracion": ["Administracion", "Productividad"],
    "Calidad": ["Calidad", "Procesos"],
    "Finanzas": ["Administracion", "Productividad"],
    "Logistica": ["Operaciones", "Procesos"],
    "Mantenimiento": ["Operaciones", "Seguridad"],
    "Marketing": ["Comunicacion", "Desarrollo Profesional"],
    "Operaciones": ["Operaciones", "Procesos"],
    "Produccion": ["Operaciones", "Calidad", "Seguridad"],
    "Recursos Humanos": [
        "Liderazgo",
        "Comunicacion",
        "Desarrollo Profesional",
        "Normatividad",
    ],
    "Seguridad Industrial": ["Seguridad", "Normatividad"],
    "Sistemas": ["Tecnologia", "Seguridad"],
    "Ventas": ["Comunicacion", "Liderazgo", "Productividad"],
}


def convertir_horas(valor):
    """Convierte una duración a número sin interrumpir el análisis."""

    try:
        horas = float(valor or 0)

        if horas < 0:
            return 0

        return horas

    except (TypeError, ValueError):
        return 0


def obtener_nombre_empleado(empleado):
    """Construye el nombre completo del empleado."""

    partes = [
        empleado.get("nombre", ""),
        empleado.get("apellido", ""),
    ]

    return " ".join(
        str(parte).strip()
        for parte in partes
        if parte and str(parte).strip()
    )


def preparar_resultado_visual(
    resultado,
    curso_objetivo,
    cursos_completados,
):
    """
    Prepara la información de una secuencia para presentarla
    de forma ordenada en la interfaz.
    """

    if not resultado or not resultado.get("exito"):
        return resultado, []

    ruta = resultado.get("ruta", []) or []
    ruta_visual = []

    ids_ruta = {
        curso.get("curso_id")
        for curso in ruta
        if curso.get("curso_id")
    }

    for posicion, curso in enumerate(ruta, start=1):
        curso_id = curso.get("curso_id")

        prerequisitos = curso.get("prerequisitos") or []

        prerequisitos_completados = [
            prerequisito
            for prerequisito in prerequisitos
            if prerequisito in cursos_completados
        ]

        prerequisitos_pendientes = [
            prerequisito
            for prerequisito in prerequisitos
            if prerequisito not in cursos_completados
            and prerequisito in ids_ruta
        ]

        duracion = convertir_horas(
            curso.get("duracion_horas", 0)
        )

        ruta_visual.append({
            "numero": posicion,
            "curso_id": curso_id,
            "nombre": curso.get("nombre", ""),
            "categoria": curso.get("categoria", ""),
            "descripcion": curso.get("descripcion", ""),
            "duracion_horas": duracion,
            "prioridad": curso.get("prioridad", ""),
            "es_objetivo": curso_id == curso_objetivo,
            "prerequisitos_completados": prerequisitos_completados,
            "prerequisitos_pendientes": prerequisitos_pendientes,
        })

    resultado["ruta_visual"] = ruta_visual

    resultado["horas_pendientes"] = round(
        sum(
            curso["duracion_horas"]
            for curso in ruta_visual
        ),
        1,
    )

    resultado["cantidad_pendientes"] = len(ruta_visual)

    resultado["objetivo_completado"] = resultado.get(
        "objetivo_completado",
        False,
    )

    return resultado, ruta_visual


def obtener_cursos_completados(db):
    """
    Obtiene en una sola consulta los cursos completados
    y los agrupa por empleado.
    """

    completados_por_empleado = {}

    registros = db.capacitaciones.find(
        {
            "estado": "completada",
        },
        {
            "_id": 0,
            "empleado_id": 1,
            "curso_id": 1,
        },
    )

    for registro in registros:
        empleado_id = registro.get("empleado_id")
        curso_id = registro.get("curso_id")

        if not empleado_id or not curso_id:
            continue

        if empleado_id not in completados_por_empleado:
            completados_por_empleado[empleado_id] = set()

        completados_por_empleado[empleado_id].add(curso_id)

    return completados_por_empleado


def preparar_resumen_empleado(
    empleado,
    cursos_activos,
    completados_por_empleado,
):
    """
    Calcula los indicadores generales de capacitación
    para un empleado.
    """

    empleado_id = empleado.get("numero_empleado", "")
    departamento = str(
        empleado.get("departamento", "")
    ).strip()

    categorias = DEPARTAMENTOS_CATEGORIAS.get(
        departamento,
        [],
    )

    cursos_departamento = [
        curso
        for curso in cursos_activos
        if curso.get("categoria") in categorias
    ]

    cursos_completados = completados_por_empleado.get(
        empleado_id,
        set(),
    )

    ids_cursos_departamento = {
        curso.get("curso_id")
        for curso in cursos_departamento
        if curso.get("curso_id")
    }

    ids_completados_departamento = (
        ids_cursos_departamento & cursos_completados
    )

    cursos_pendientes = [
        curso
        for curso in cursos_departamento
        if curso.get("curso_id") not in cursos_completados
    ]

    horas_pendientes = sum(
        convertir_horas(curso.get("duracion_horas", 0))
        for curso in cursos_pendientes
    )

    return {
        "numero_empleado": empleado_id,
        "nombre": obtener_nombre_empleado(empleado),
        "departamento": departamento,
        "categorias": categorias,
        "total_cursos": len(cursos_departamento),
        "cursos_completados": len(ids_completados_departamento),
        "cursos_pendientes": len(cursos_pendientes),
        "horas_pendientes": round(horas_pendientes, 1),
        "tiene_cursos": bool(cursos_departamento),
        "tiene_categorias": bool(categorias),
    }


@staff_member_required(login_url="iniciar_sesion")
def rutas_capacitacion(request):

    db = obtener_base_datos()

    # ---------------------------------------------------------
    # 1. Catálogo de cursos
    # ---------------------------------------------------------

    cursos = list(
        db.cursos.find(
            {},
            {"_id": 0},
        ).sort("nombre", 1)
    )

    cursos_activos = [
        curso
        for curso in cursos
        if str(curso.get("estado", "activo")).lower() == "activo"
        and curso.get("curso_id")
    ]

    # ---------------------------------------------------------
    # 2. Obtener el historial de capacitación
    # ---------------------------------------------------------

    completados_por_empleado = obtener_cursos_completados(db)

    # ---------------------------------------------------------
    # 3. Obtener todos los empleados
    # ---------------------------------------------------------

    empleados_bd = list(
        db.empleados.find(
            {},
            {
                "_id": 0,
                "numero_empleado": 1,
                "nombre": 1,
                "apellido": 1,
                "departamento": 1,
            },
        ).sort("numero_empleado", 1)
    )

    # ---------------------------------------------------------
    # 4. Preparar resumen de cada empleado
    # ---------------------------------------------------------

    resumenes_empleados = []

    for empleado_bd in empleados_bd:

        resumen = preparar_resumen_empleado(
            empleado_bd,
            cursos_activos,
            completados_por_empleado,
        )

        resumenes_empleados.append(resumen)

    # ---------------------------------------------------------
    # 5. Filtros generales
    # ---------------------------------------------------------

    filtro_departamento = request.GET.get(
        "departamento",
        "",
    ).strip()

    busqueda_empleado = request.GET.get(
        "buscar",
        "",
    ).strip()

    empleados_filtrados = resumenes_empleados

    if filtro_departamento:
        empleados_filtrados = [
            empleado
            for empleado in empleados_filtrados
            if empleado["departamento"] == filtro_departamento
        ]

    if busqueda_empleado:
        busqueda_normalizada = busqueda_empleado.lower()

        empleados_filtrados = [
            empleado
            for empleado in empleados_filtrados
            if (
                busqueda_normalizada
                in empleado["numero_empleado"].lower()
                or busqueda_normalizada
                in empleado["nombre"].lower()
            )
        ]

    # ---------------------------------------------------------
    # 6. Indicadores generales
    # ---------------------------------------------------------

    total_empleados = len(resumenes_empleados)

    empleados_con_cursos = sum(
        1
        for empleado in resumenes_empleados
        if empleado["tiene_cursos"]
    )

    empleados_sin_cursos = (
        total_empleados - empleados_con_cursos
    )

    total_cursos_pendientes = sum(
        empleado["cursos_pendientes"]
        for empleado in resumenes_empleados
    )

    total_cursos_completados = sum(
        empleado["cursos_completados"]
        for empleado in resumenes_empleados
    )

    total_horas_pendientes = round(
        sum(
            empleado["horas_pendientes"]
            for empleado in resumenes_empleados
        ),
        1,
    )

    departamentos = sorted(
        {
            empleado["departamento"]
            for empleado in resumenes_empleados
            if empleado["departamento"]
        }
    )

    # ---------------------------------------------------------
    # 7. Paginación
    # ---------------------------------------------------------

    paginador = Paginator(
        empleados_filtrados,
        25,
    )

    numero_pagina = request.GET.get("page", 1)

    try:
        empleados_pagina = paginador.page(numero_pagina)

    except PageNotAnInteger:
        empleados_pagina = paginador.page(1)

    except EmptyPage:
        empleados_pagina = paginador.page(
            paginador.num_pages
        )

    # ---------------------------------------------------------
    # 8. Variables para la consulta individual
    # ---------------------------------------------------------

    resultado = None
    resultado_astar = None

    empleado = None
    curso_objetivo = None

    empleado_id = ""
    curso_seleccionado = ""

    nombre_empleado = ""
    departamento_empleado = ""

    mensaje_error = ""

    cursos_completados = set()

    ruta_visual = []
    ruta_visual_astar = []

    categorias_departamento = []
    cursos_departamento = []

    # ---------------------------------------------------------
    # 9. Consultar empleado y curso seleccionados
    # ---------------------------------------------------------

    if request.method == "POST":

        empleado_id = request.POST.get(
            "empleado_id",
            "",
        ).strip()

        curso_seleccionado = request.POST.get(
            "curso_id",
            "",
        ).strip()

    else:

        empleado_id = request.GET.get(
            "empleado_id",
            "",
        ).strip()

        curso_seleccionado = request.GET.get(
            "curso_id",
            "",
        ).strip()

    if empleado_id:

        empleado = db.empleados.find_one(
            {
                "numero_empleado": empleado_id,
            },
            {
                "_id": 0,
            },
        )

        if not empleado:

            mensaje_error = (
                "No se encontró información del empleado seleccionado."
            )

        else:

            nombre_empleado = obtener_nombre_empleado(
                empleado
            )

            departamento_empleado = str(
                empleado.get("departamento", "")
            ).strip()

            categorias_departamento = (
                DEPARTAMENTOS_CATEGORIAS.get(
                    departamento_empleado,
                    [],
                )
            )

            if not categorias_departamento:

                mensaje_error = (
                    "No hay una clasificación de capacitación "
                    "disponible para el departamento seleccionado."
                )

            else:

                cursos_departamento = [
                    curso
                    for curso in cursos_activos
                    if curso.get("categoria")
                    in categorias_departamento
                ]

                # Recuperar los cursos completados del empleado.
                cursos_completados = (
                    completados_por_empleado.get(
                        empleado_id,
                        set(),
                    )
                )

                if curso_seleccionado:

                    curso_objetivo = next(
                        (
                            curso
                            for curso in cursos_departamento
                            if curso.get("curso_id")
                            == curso_seleccionado
                        ),
                        None,
                    )

                    if not curso_objetivo:

                        mensaje_error = (
                            "La capacitación seleccionada no "
                            "corresponde a las categorías asignadas "
                            "al departamento del empleado."
                        )

                    elif curso_seleccionado in cursos_completados:

                        mensaje_error = (
                            "El empleado ya completó esta capacitación. "
                            "Puede seleccionarse otro curso pendiente."
                        )

                    else:

                        # -----------------------------------------
                        # 10. Generar las dos propuestas de secuencia
                        # -----------------------------------------

                        resultado = buscar_ruta_capacitacion(
                            cursos=cursos_activos,
                            curso_objetivo=curso_seleccionado,
                            cursos_completados=cursos_completados,
                        )

                        resultado, ruta_visual = (
                            preparar_resultado_visual(
                                resultado,
                                curso_seleccionado,
                                cursos_completados,
                            )
                        )

                        resultado_astar = buscar_ruta_optima(
                            cursos=cursos_activos,
                            curso_objetivo=curso_seleccionado,
                            cursos_completados=cursos_completados,
                        )

                        resultado_astar, ruta_visual_astar = (
                            preparar_resultado_visual(
                                resultado_astar,
                                curso_seleccionado,
                                cursos_completados,
                            )
                        )

                        # -----------------------------------------
                        # 11. Información del curso objetivo
                        # -----------------------------------------

                        if resultado:

                            resultado["curso_objetivo"] = (
                                curso_objetivo.get("nombre", "")
                            )

                            resultado["curso_objetivo_id"] = (
                                curso_seleccionado
                            )

                        if resultado_astar:

                            resultado_astar["curso_objetivo"] = (
                                curso_objetivo.get("nombre", "")
                            )

                            resultado_astar["curso_objetivo_id"] = (
                                curso_seleccionado
                            )

                        # -----------------------------------------
                        # 12. Comparación de resultados
                        # -----------------------------------------

                        if (
                            resultado
                            and resultado_astar
                            and resultado.get("exito")
                            and resultado_astar.get("exito")
                        ):

                            horas_bfs = convertir_horas(
                                resultado.get("duracion_total", 0)
                            )

                            horas_astar = convertir_horas(
                                resultado_astar.get(
                                    "duracion_total",
                                    0,
                                )
                            )

                            diferencia = round(
                                abs(horas_bfs - horas_astar),
                                2,
                            )

                            resultado["diferencia_horas"] = (
                                diferencia
                            )

                            resultado_astar["diferencia_horas"] = (
                                diferencia
                            )

    # ---------------------------------------------------------
    # 13. Contexto de la plantilla
    # ---------------------------------------------------------

    contexto = {

        # Catálogo
        "cursos": cursos_activos,
        "cursos_activos": cursos_activos,

        # Listado general
        "empleados": empleados_pagina.object_list,
        "empleados_pagina": empleados_pagina,
        "total_empleados": total_empleados,
        "empleados_con_cursos": empleados_con_cursos,
        "empleados_sin_cursos": empleados_sin_cursos,

        # Indicadores
        "total_cursos_pendientes": total_cursos_pendientes,
        "total_cursos_completados": total_cursos_completados,
        "total_horas_pendientes": total_horas_pendientes,

        # Filtros
        "departamentos": departamentos,
        "filtro_departamento": filtro_departamento,
        "busqueda_empleado": busqueda_empleado,
        "total_empleados_filtrados": len(empleados_filtrados),

        # Consulta individual
        "empleado": empleado,
        "empleado_id": empleado_id,
        "nombre_empleado": nombre_empleado,
        "departamento_empleado": departamento_empleado,

        "curso_objetivo": curso_objetivo,
        "curso_seleccionado": curso_seleccionado,

        "categorias_departamento": categorias_departamento,
        "cursos_departamento": cursos_departamento,

        # Secuencias
        "resultado": resultado,
        "resultado_astar": resultado_astar,

        "ruta_visual": ruta_visual,
        "ruta_visual_astar": ruta_visual_astar,

        # Historial
        "cursos_completados": cursos_completados,

        # Mensajes
        "mensaje_error": mensaje_error,
    }

    return render(
        request,
        "dashboard/rutas_capacitacion.html",
        contexto,
    )
