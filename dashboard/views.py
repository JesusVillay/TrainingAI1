
import json
import re
from math import ceil
from pathlib import Path

from django.conf import settings
from django.shortcuts import render, redirect
from django.http import Http404
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Q

from services.mongodb.database import obtener_base_datos
from usuarios.models import PerfilEmpleado


# =====================================================
# CARGA DE MÉTRICAS DE INTELIGENCIA ARTIFICIAL
# =====================================================

def cargar_metricas_ia():
    """
    Carga los resultados de los modelos entrenados
    desde los archivos JSON de métricas.
    """

    ruta_metricas = (
        Path(settings.BASE_DIR)
        / "modelos_ia"
        / "entrenados"
    )

    archivos = {
        "random_forest": "metricas_random_forest.json",
        "deep_learning": "metricas_deep_learning.json",
        "cnn": "metricas_cnn.json",
        "kmeans": "metricas_kmeans.json",
        "pca": "metricas_pca.json",
    }

    resultados = {}

    for nombre, archivo in archivos.items():
        ruta = ruta_metricas / archivo

        try:
            with open(ruta, "r", encoding="utf-8") as archivo_json:
                resultados[nombre] = json.load(archivo_json)

        except (FileNotFoundError, json.JSONDecodeError, OSError):
            resultados[nombre] = {}

    return resultados


# =====================================================
# PANEL PRINCIPAL
# =====================================================

def inicio(request):
    db = obtener_base_datos()

    total_empleados = db.empleados.count_documents({})
    total_cursos = db.cursos.count_documents({})
    total_capacitaciones = db.capacitaciones.count_documents({})
    total_evaluaciones = db.evaluaciones.count_documents({})

    capacitaciones_completadas = db.capacitaciones.count_documents({
        "estado": "completada"
    })

    capacitaciones_vencidas = db.capacitaciones.count_documents({
        "estado": "vencida"
    })

    capacitaciones_en_progreso = db.capacitaciones.count_documents({
        "estado": "en_progreso"
    })

    capacitaciones_pendientes = db.capacitaciones.count_documents({
        "estado": "pendiente"
    })

    capacitaciones_clasificadas = (
        capacitaciones_completadas
        + capacitaciones_vencidas
        + capacitaciones_en_progreso
        + capacitaciones_pendientes
    )

    capacitaciones_restantes = max(
        0,
        total_capacitaciones - capacitaciones_clasificadas
    )

    if total_capacitaciones > 0:
        porcentaje_completadas = round(
            capacitaciones_completadas / total_capacitaciones * 100, 1
        )

        porcentaje_vencidas = round(
            capacitaciones_vencidas / total_capacitaciones * 100, 1
        )

        porcentaje_en_progreso = round(
            capacitaciones_en_progreso / total_capacitaciones * 100, 1
        )

        porcentaje_pendientes = round(
            capacitaciones_pendientes / total_capacitaciones * 100, 1
        )

    else:
        porcentaje_completadas = 0
        porcentaje_vencidas = 0
        porcentaje_en_progreso = 0
        porcentaje_pendientes = 0

    # -------------------------------------------------
    # EMPLEADOS POR DEPARTAMENTO
    # -------------------------------------------------

    departamentos = list(db.empleados.aggregate([
        {
            "$group": {
                "_id": {
                    "$ifNull": ["$departamento", "Sin departamento"]
                },
                "total": {"$sum": 1}
            }
        },
        {"$sort": {"total": -1}},
        {"$limit": 10}
    ]))

    # -------------------------------------------------
    # CURSOS POR CATEGORÍA
    # -------------------------------------------------

    categorias = list(db.cursos.aggregate([
        {
            "$group": {
                "_id": {
                    "$ifNull": ["$categoria", "Sin categoría"]
                },
                "total": {"$sum": 1}
            }
        },
        {"$sort": {"total": -1}}
    ]))

    # -------------------------------------------------
    # DATOS PARA GRÁFICAS
    # -------------------------------------------------

    datos_estados = {
        "labels": [
            "Completadas",
            "Vencidas",
            "En progreso",
            "Pendientes",
            "Otras"
        ],
        "valores": [
            capacitaciones_completadas,
            capacitaciones_vencidas,
            capacitaciones_en_progreso,
            capacitaciones_pendientes,
            capacitaciones_restantes
        ]
    }

    datos_departamentos = {
        "labels": [
            str(item["_id"])
            for item in departamentos
        ],
        "valores": [
            item["total"]
            for item in departamentos
        ]
    }

    datos_categorias = {
        "labels": [
            str(item["_id"])
            for item in categorias
        ],
        "valores": [
            item["total"]
            for item in categorias
        ]
    }

    # -------------------------------------------------
    # RESULTADOS DE INTELIGENCIA ARTIFICIAL
    # -------------------------------------------------

    metricas_ia = cargar_metricas_ia()

    random_forest = metricas_ia.get("random_forest", {})
    deep_learning = metricas_ia.get("deep_learning", {})
    cnn = metricas_ia.get("cnn", {})
    kmeans = metricas_ia.get("kmeans", {})
    pca = metricas_ia.get("pca", {})

    # Convertir métricas decimales a porcentajes
    exactitud_random_forest = round(
        random_forest.get("accuracy", 0) * 100, 2
    )

    exactitud_deep_learning = round(
        deep_learning.get("accuracy", 0) * 100, 2
    )

    exactitud_cnn = round(
        cnn.get("accuracy", 0) * 100, 2
    )

    precision_random_forest = round(
        random_forest.get("precision", 0) * 100, 2
    )

    precision_deep_learning = round(
        deep_learning.get("precision", 0) * 100, 2
    )

    precision_cnn = round(
        cnn.get("precision", 0) * 100, 2
    )

    # -------------------------------------------------
    # CONTEXTO DEL PANEL PRINCIPAL
    # -------------------------------------------------

    contexto = {
        "total_empleados": total_empleados,
        "total_cursos": total_cursos,
        "total_capacitaciones": total_capacitaciones,
        "total_evaluaciones": total_evaluaciones,

        "capacitaciones_completadas": capacitaciones_completadas,
        "capacitaciones_vencidas": capacitaciones_vencidas,
        "capacitaciones_en_progreso": capacitaciones_en_progreso,
        "capacitaciones_pendientes": capacitaciones_pendientes,
        "capacitaciones_restantes": capacitaciones_restantes,

        "porcentaje_completadas": porcentaje_completadas,
        "porcentaje_vencidas": porcentaje_vencidas,
        "porcentaje_en_progreso": porcentaje_en_progreso,
        "porcentaje_pendientes": porcentaje_pendientes,

        "datos_estados": datos_estados,
        "datos_departamentos": datos_departamentos,
        "datos_categorias": datos_categorias,

        # Resultados de inteligencia artificial
        "random_forest": random_forest,
        "deep_learning": deep_learning,
        "cnn": cnn,
        "kmeans": kmeans,
        "pca": pca,

        "total_registros_ia": random_forest.get(
            "total_registros", 0
        ),

        "exactitud_random_forest": exactitud_random_forest,
        "exactitud_deep_learning": exactitud_deep_learning,
        "exactitud_cnn": exactitud_cnn,

        "precision_random_forest": precision_random_forest,
        "precision_deep_learning": precision_deep_learning,
        "precision_cnn": precision_cnn,

        "grupos_kmeans": kmeans.get("numero_grupos", 0),
        "perfiles_kmeans": kmeans.get("grupos", []),

        "varianza_pca": round(
            pca.get("varianza_acumulada_porcentaje", 0), 2
        ),
    }

    return render(request, "dashboard/inicio.html", contexto)


# =====================================================
# LISTA DE EMPLEADOS
# =====================================================

def lista_empleados(request):
    db = obtener_base_datos()

    busqueda = request.GET.get("q", "").strip()
    filtro = {}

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
                }
            ]
        }

    total_empleados = db.empleados.count_documents(filtro)
    por_pagina = 20

    try:
        pagina_actual = int(request.GET.get("page", 1))
    except (ValueError, TypeError):
        pagina_actual = 1

    total_paginas = max(1, ceil(total_empleados / por_pagina))
    pagina_actual = max(1, min(pagina_actual, total_paginas))

    empleados = list(
        db.empleados.find(filtro, {"_id": 0})
        .sort("numero_empleado", 1)
        .skip((pagina_actual - 1) * por_pagina)
        .limit(por_pagina)
    )

    contexto = {
        "empleados": empleados,
        "busqueda": busqueda,
        "total_empleados": total_empleados,
        "pagina_actual": pagina_actual,
        "total_paginas": total_paginas,
        "tiene_anterior": pagina_actual > 1,
        "tiene_siguiente": pagina_actual < total_paginas,
        "pagina_anterior": pagina_actual - 1,
        "pagina_siguiente": pagina_actual + 1,
    }

    return render(request, "dashboard/empleados.html", contexto)


# =====================================================
# DETALLE DE EMPLEADO
# =====================================================

def detalle_empleado(request, numero_empleado):
    db = obtener_base_datos()

    empleado = db.empleados.find_one(
        {"numero_empleado": numero_empleado},
        {"_id": 0}
    )

    if not empleado:
        raise Http404("Empleado no encontrado")

    capacitaciones = list(
        db.capacitaciones.find(
            {"empleado_id": numero_empleado},
            {"_id": 0}
        ).sort("fecha_asignacion", -1)
    )

    evaluaciones = list(
        db.evaluaciones.find(
            {"empleado_id": numero_empleado},
            {"_id": 0}
        ).sort("fecha_evaluacion", -1)
    )

    for capacitacion in capacitaciones:
        curso = db.cursos.find_one(
            {"curso_id": capacitacion.get("curso_id")},
            {"_id": 0}
        )
        capacitacion["curso"] = curso or {}

    for evaluacion in evaluaciones:
        curso = db.cursos.find_one(
            {"curso_id": evaluacion.get("curso_id")},
            {"_id": 0}
        )
        evaluacion["curso"] = curso or {}

    contexto = {
        "empleado": empleado,
        "capacitaciones": capacitaciones,
        "evaluaciones": evaluaciones,
        "total_capacitaciones": len(capacitaciones),
        "total_evaluaciones": len(evaluaciones),

        "completadas": sum(
            1 for c in capacitaciones
            if c.get("estado") == "completada"
        ),

        "pendientes": sum(
            1 for c in capacitaciones
            if c.get("estado") == "pendiente"
        ),

        "vencidas": sum(
            1 for c in capacitaciones
            if c.get("estado") == "vencida"
        ),
    }

    return render(
        request,
        "dashboard/detalle_empleado.html",
        contexto
    )


# =====================================================
# CURSOS
# =====================================================

def cursos(request):
    db = obtener_base_datos()

    mensaje = ""
    tipo_mensaje = "exito"

    if request.method == "POST":
        accion = request.POST.get("accion", "")

        if accion == "guardar":
            curso_id = request.POST.get("curso_id", "").strip()
            nombre = request.POST.get("nombre", "").strip()
            categoria = request.POST.get("categoria", "").strip()
            descripcion = request.POST.get("descripcion", "").strip()
            prioridad = request.POST.get("prioridad", "media")
            estado = request.POST.get("estado", "activo")

            prerequisitos = [
                x.strip()
                for x in request.POST.get(
                    "prerequisitos", ""
                ).split(",")
                if x.strip()
            ]

            try:
                duracion_horas = int(
                    request.POST.get("duracion_horas", 0)
                )
            except (ValueError, TypeError):
                duracion_horas = 0

            if not nombre or not categoria or duracion_horas <= 0:
                mensaje = (
                    "Completa los campos obligatorios "
                    "y verifica la duración."
                )
                tipo_mensaje = "error"

            else:
                datos = {
                    "nombre": nombre,
                    "categoria": categoria,
                    "descripcion": descripcion,
                    "duracion_horas": duracion_horas,
                    "prioridad": prioridad,
                    "prerequisitos": prerequisitos,
                    "estado": estado,
                }

                if curso_id:
                    resultado = db.cursos.update_one(
                        {"curso_id": curso_id},
                        {"$set": datos}
                    )

                    if resultado.matched_count:
                        mensaje = "El curso se actualizó correctamente."
                    else:
                        mensaje = (
                            "No se encontró el curso "
                            "que intentas editar."
                        )
                        tipo_mensaje = "error"

                else:
                    existentes = db.cursos.find(
                        {"curso_id": {"$regex": r"^CUR-\d+$"}},
                        {"curso_id": 1, "_id": 0}
                    )

                    numeros = [
                        int(item["curso_id"].split("-")[1])
                        for item in existentes
                    ]

                    nuevo_numero = max(numeros, default=0) + 1
                    nuevo_id = f"CUR-{nuevo_numero:03d}"

                    datos["curso_id"] = nuevo_id
                    datos["origen"] = "registro_manual"

                    db.cursos.insert_one(datos)

                    mensaje = (
                        f"Curso registrado correctamente "
                        f"con ID {nuevo_id}."
                    )

        elif accion == "eliminar":
            curso_id = request.POST.get("curso_id", "").strip()

            asignaciones = db.capacitaciones.count_documents({
                "curso_id": curso_id
            })

            if asignaciones > 0:
                mensaje = (
                    f"No se puede eliminar {curso_id} porque tiene "
                    f"{asignaciones} capacitaciones relacionadas."
                )
                tipo_mensaje = "error"

            else:
                resultado = db.cursos.delete_one({
                    "curso_id": curso_id
                })

                if resultado.deleted_count:
                    mensaje = "El curso se eliminó correctamente."
                else:
                    mensaje = "No se encontró el curso."
                    tipo_mensaje = "error"

    busqueda = request.GET.get("q", "").strip()
    categoria_filtro = request.GET.get("categoria", "").strip()

    filtro = {}

    if busqueda:
        expresion = re.escape(busqueda)

        filtro["$or"] = [
            {"curso_id": {"$regex": expresion, "$options": "i"}},
            {"nombre": {"$regex": expresion, "$options": "i"}},
            {"descripcion": {"$regex": expresion, "$options": "i"}},
        ]

    if categoria_filtro:
        filtro["categoria"] = categoria_filtro

    total_cursos = db.cursos.count_documents(filtro)
    por_pagina = 20

    try:
        pagina_actual = int(request.GET.get("page", 1))
    except (ValueError, TypeError):
        pagina_actual = 1

    total_paginas = max(1, ceil(total_cursos / por_pagina))
    pagina_actual = max(1, min(pagina_actual, total_paginas))

    lista_cursos = list(
        db.cursos.find(filtro, {"_id": 0})
        .sort("curso_id", 1)
        .skip((pagina_actual - 1) * por_pagina)
        .limit(por_pagina)
    )

    categorias = db.cursos.distinct("categoria")
    categorias = sorted([c for c in categorias if c])

    curso_editar = None
    editar_id = request.GET.get("editar", "").strip()

    if editar_id:
        curso_editar = db.cursos.find_one(
            {"curso_id": editar_id},
            {"_id": 0}
        )

    contexto = {
        "cursos": lista_cursos,
        "total_cursos": total_cursos,
        "busqueda": busqueda,
        "categoria_filtro": categoria_filtro,
        "categorias": categorias,
        "curso_editar": curso_editar,
        "pagina_actual": pagina_actual,
        "total_paginas": total_paginas,
        "tiene_anterior": pagina_actual > 1,
        "tiene_siguiente": pagina_actual < total_paginas,
        "pagina_anterior": pagina_actual - 1,
        "pagina_siguiente": pagina_actual + 1,
        "mensaje": mensaje,
        "tipo_mensaje": tipo_mensaje,
    }

    return render(request, "dashboard/cursos.html", contexto)


# =====================================================
# CAPACITACIONES
# =====================================================

def capacitaciones(request):
    from datetime import datetime

    db = obtener_base_datos()

    mensaje = ""
    tipo_mensaje = "exito"

    if request.method == "POST":
        accion = request.POST.get("accion", "")

        if accion == "actualizar":
            asignacion_id = request.POST.get(
                "asignacion_id", ""
            ).strip()

            nuevo_estado = request.POST.get("estado", "").strip()

            try:
                porcentaje = int(
                    request.POST.get("porcentaje_avance", 0)
                )
            except (ValueError, TypeError):
                porcentaje = -1

            estados_validos = [
                "completada",
                "en_progreso",
                "pendiente",
                "vencida"
            ]

            if nuevo_estado not in estados_validos:
                mensaje = "El estado seleccionado no es válido."
                tipo_mensaje = "error"

            elif porcentaje < 0 or porcentaje > 100:
                mensaje = "El avance debe estar entre 0 y 100."
                tipo_mensaje = "error"

            elif not asignacion_id:
                mensaje = (
                    "No se recibió el identificador "
                    "de la capacitación."
                )
                tipo_mensaje = "error"

            else:
                datos_actualizacion = {
                    "estado": nuevo_estado,
                    "porcentaje_avance": porcentaje
                }

                if nuevo_estado == "completada":
                    datos_actualizacion["porcentaje_avance"] = 100
                    datos_actualizacion["fecha_completado"] = datetime.now()

                else:
                    datos_actualizacion["fecha_completado"] = None

                resultado = db.capacitaciones.update_one(
                    {"asignacion_id": asignacion_id},
                    {"$set": datos_actualizacion}
                )

                if resultado.matched_count:
                    mensaje = (
                        "La capacitación se actualizó correctamente."
                    )
                else:
                    mensaje = (
                        "No se encontró la capacitación solicitada."
                    )
                    tipo_mensaje = "error"

    busqueda = request.GET.get("q", "").strip()
    estado_filtro = request.GET.get("estado", "").strip()

    filtro = {}

    if busqueda:
        expresion = re.escape(busqueda)

        empleados_encontrados = db.empleados.find(
            {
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
                    }
                ]
            },
            {"numero_empleado": 1, "_id": 0}
        )

        cursos_encontrados = db.cursos.find(
            {
                "$or": [
                    {
                        "curso_id": {
                            "$regex": expresion,
                            "$options": "i"
                        }
                    },
                    {
                        "nombre": {
                            "$regex": expresion,
                            "$options": "i"
                        }
                    }
                ]
            },
            {"curso_id": 1, "_id": 0}
        )

        ids_empleados = [
            x["numero_empleado"]
            for x in empleados_encontrados
        ]

        ids_cursos = [
            x["curso_id"]
            for x in cursos_encontrados
        ]

        condiciones = [
            {
                "asignacion_id": {
                    "$regex": expresion,
                    "$options": "i"
                }
            },
            {
                "empleado_id": {
                    "$regex": expresion,
                    "$options": "i"
                }
            },
            {
                "curso_id": {
                    "$regex": expresion,
                    "$options": "i"
                }
            }
        ]

        if ids_empleados:
            condiciones.append({
                "empleado_id": {"$in": ids_empleados}
            })

        if ids_cursos:
            condiciones.append({
                "curso_id": {"$in": ids_cursos}
            })

        filtro["$or"] = condiciones

    estados_validos = [
        "completada",
        "en_progreso",
        "pendiente",
        "vencida"
    ]

    if estado_filtro in estados_validos:
        filtro["estado"] = estado_filtro
    else:
        estado_filtro = ""

    total_capacitaciones = db.capacitaciones.count_documents({})

    total_completadas = db.capacitaciones.count_documents({
        "estado": "completada"
    })

    total_en_progreso = db.capacitaciones.count_documents({
        "estado": "en_progreso"
    })

    total_pendientes = db.capacitaciones.count_documents({
        "estado": "pendiente"
    })

    total_vencidas = db.capacitaciones.count_documents({
        "estado": "vencida"
    })

    total_resultados = db.capacitaciones.count_documents(filtro)
    por_pagina = 20

    try:
        pagina_actual = int(request.GET.get("page", 1))
    except (ValueError, TypeError):
        pagina_actual = 1

    total_paginas = max(1, ceil(total_resultados / por_pagina))
    pagina_actual = max(1, min(pagina_actual, total_paginas))

    registros = list(
        db.capacitaciones.find(filtro, {"_id": 0})
        .sort("fecha_asignacion", -1)
        .skip((pagina_actual - 1) * por_pagina)
        .limit(por_pagina)
    )

    empleados_ids = list({
        x.get("empleado_id")
        for x in registros
        if x.get("empleado_id")
    })

    cursos_ids = list({
        x.get("curso_id")
        for x in registros
        if x.get("curso_id")
    })

    empleados = {
        x["numero_empleado"]: x
        for x in db.empleados.find(
            {"numero_empleado": {"$in": empleados_ids}},
            {"_id": 0}
        )
    }

    cursos_catalogo = {
        x["curso_id"]: x
        for x in db.cursos.find(
            {"curso_id": {"$in": cursos_ids}},
            {"_id": 0}
        )
    }

    for registro in registros:
        empleado = empleados.get(
            registro.get("empleado_id"), {}
        )

        curso = cursos_catalogo.get(
            registro.get("curso_id"), {}
        )

        registro["nombre_empleado"] = (
            empleado.get("nombre", "Empleado")
            + " "
            + empleado.get("apellido", "")
        ).strip()

        registro["nombre_curso"] = curso.get(
            "nombre", "Curso no encontrado"
        )

        registro["porcentaje_avance"] = max(
            0,
            min(
                100,
                int(registro.get("porcentaje_avance", 0) or 0)
            )
        )

    contexto = {
        "capacitaciones": registros,
        "total_capacitaciones": total_capacitaciones,
        "total_resultados": total_resultados,
        "total_completadas": total_completadas,
        "total_en_progreso": total_en_progreso,
        "total_pendientes": total_pendientes,
        "total_vencidas": total_vencidas,
        "busqueda": busqueda,
        "estado_filtro": estado_filtro,
        "pagina_actual": pagina_actual,
        "total_paginas": total_paginas,
        "tiene_anterior": pagina_actual > 1,
        "tiene_siguiente": pagina_actual < total_paginas,
        "pagina_anterior": pagina_actual - 1,
        "pagina_siguiente": pagina_actual + 1,
        "mensaje": mensaje,
        "tipo_mensaje": tipo_mensaje,
    }

    return render(
        request,
        "dashboard/capacitaciones.html",
        contexto
    )


# =====================================================
# EVALUACIONES
# =====================================================

def evaluaciones(request):
    db = obtener_base_datos()

    busqueda = request.GET.get("q", "").strip()
    resultado_filtro = request.GET.get("resultado", "").strip()

    filtro = {}

    resultados_validos = [
        "aprobado",
        "no_aprobado",
        "reprobado"
    ]

    if resultado_filtro in resultados_validos:
        filtro["resultado"] = resultado_filtro
    else:
        resultado_filtro = ""

    if busqueda:
        expresion = re.escape(busqueda)

        empleados_encontrados = db.empleados.find(
            {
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
                    }
                ]
            },
            {"numero_empleado": 1, "_id": 0}
        )

        cursos_encontrados = db.cursos.find(
            {
                "$or": [
                    {
                        "curso_id": {
                            "$regex": expresion,
                            "$options": "i"
                        }
                    },
                    {
                        "nombre": {
                            "$regex": expresion,
                            "$options": "i"
                        }
                    }
                ]
            },
            {"curso_id": 1, "_id": 0}
        )

        empleados_ids = [
            x["numero_empleado"]
            for x in empleados_encontrados
        ]

        cursos_ids = [
            x["curso_id"]
            for x in cursos_encontrados
        ]

        condiciones = [
            {
                "evaluacion_id": {
                    "$regex": expresion,
                    "$options": "i"
                }
            },
            {
                "empleado_id": {
                    "$regex": expresion,
                    "$options": "i"
                }
            },
            {
                "curso_id": {
                    "$regex": expresion,
                    "$options": "i"
                }
            },
            {
                "asignacion_id": {
                    "$regex": expresion,
                    "$options": "i"
                }
            }
        ]

        if empleados_ids:
            condiciones.append({
                "empleado_id": {"$in": empleados_ids}
            })

        if cursos_ids:
            condiciones.append({
                "curso_id": {"$in": cursos_ids}
            })

        filtro["$or"] = condiciones

    total_evaluaciones = db.evaluaciones.count_documents({})

    total_aprobadas = db.evaluaciones.count_documents({
        "resultado": "aprobado"
    })

    total_no_aprobadas = db.evaluaciones.count_documents({
        "resultado": "no_aprobado"
    })

    total_reprobadas = db.evaluaciones.count_documents({
        "resultado": "reprobado"
    })

    estadisticas = list(db.evaluaciones.aggregate([
        {
            "$group": {
                "_id": None,
                "promedio": {"$avg": "$calificacion"},
                "minima": {"$min": "$calificacion"},
                "maxima": {"$max": "$calificacion"}
            }
        }
    ]))

    if estadisticas:
        promedio_general = round(
            estadisticas[0]["promedio"], 2
        )

        calificacion_minima = estadisticas[0]["minima"]
        calificacion_maxima = estadisticas[0]["maxima"]

    else:
        promedio_general = 0
        calificacion_minima = 0
        calificacion_maxima = 0

    total_resultados = db.evaluaciones.count_documents(filtro)
    por_pagina = 20

    try:
        pagina_actual = int(request.GET.get("page", 1))
    except (ValueError, TypeError):
        pagina_actual = 1

    total_paginas = max(1, ceil(total_resultados / por_pagina))
    pagina_actual = max(1, min(pagina_actual, total_paginas))

    registros = list(
        db.evaluaciones.find(filtro, {"_id": 0})
        .sort("fecha_evaluacion", -1)
        .skip((pagina_actual - 1) * por_pagina)
        .limit(por_pagina)
    )

    empleados_ids = list({
        x.get("empleado_id")
        for x in registros
        if x.get("empleado_id")
    })

    cursos_ids = list({
        x.get("curso_id")
        for x in registros
        if x.get("curso_id")
    })

    empleados = {
        x["numero_empleado"]: x
        for x in db.empleados.find(
            {"numero_empleado": {"$in": empleados_ids}},
            {"_id": 0}
        )
    }

    cursos_catalogo = {
        x["curso_id"]: x
        for x in db.cursos.find(
            {"curso_id": {"$in": cursos_ids}},
            {"_id": 0}
        )
    }

    for registro in registros:
        empleado = empleados.get(
            registro.get("empleado_id"), {}
        )

        curso = cursos_catalogo.get(
            registro.get("curso_id"), {}
        )

        registro["nombre_empleado"] = (
            empleado.get("nombre", "Empleado")
            + " "
            + empleado.get("apellido", "")
        ).strip()

        registro["nombre_curso"] = curso.get(
            "nombre", "Curso no encontrado"
        )

    contexto = {
        "evaluaciones": registros,
        "busqueda": busqueda,
        "resultado_filtro": resultado_filtro,
        "total_evaluaciones": total_evaluaciones,
        "total_resultados": total_resultados,
        "total_aprobadas": total_aprobadas,
        "total_no_aprobadas": total_no_aprobadas,
        "total_reprobadas": total_reprobadas,
        "promedio_general": promedio_general,
        "calificacion_minima": calificacion_minima,
        "calificacion_maxima": calificacion_maxima,
        "pagina_actual": pagina_actual,
        "total_paginas": total_paginas,
        "tiene_anterior": pagina_actual > 1,
        "tiene_siguiente": pagina_actual < total_paginas,
        "pagina_anterior": pagina_actual - 1,
        "pagina_siguiente": pagina_actual + 1,
    }

    return render(
        request,
        "dashboard/evaluaciones.html",
        contexto
    )


# =====================================================
# CONFIGURACIÓN
# =====================================================

def configuracion(request):
    estado_conexion = "Desconectado"
    nombre_base_datos = "No disponible"
    colecciones = []
    total_colecciones = 0
    total_registros = 0
    error_conexion = ""

    try:
        db = obtener_base_datos()

        # Verificar conexión real con MongoDB
        db.client.admin.command("ping")

        estado_conexion = "Conectado"
        nombre_base_datos = db.name

        nombres_colecciones = db.list_collection_names()
        total_colecciones = len(nombres_colecciones)

        for nombre in sorted(nombres_colecciones):
            cantidad = db[nombre].count_documents({})

            colecciones.append({
                "nombre": nombre,
                "cantidad": cantidad
            })

            total_registros += cantidad

    except Exception:
        error_conexion = (
            "No fue posible establecer conexión con MongoDB. "
            "Verifica la conexión y la configuración del archivo .env."
        )

    contexto = {
        "estado_conexion": estado_conexion,
        "nombre_base_datos": nombre_base_datos,
        "colecciones": colecciones,
        "total_colecciones": total_colecciones,
        "total_registros": total_registros,
        "error_conexion": error_conexion,
    }

    return render(
        request,
        "dashboard/configuracion.html",
        contexto
    )


# =====================================================
# ADMINISTRACIÓN DE USUARIOS
# =====================================================

@staff_member_required(login_url="iniciar_sesion")
def administracion_usuarios(request):
    """
    Muestra las cuentas de empleados almacenadas en SQLite.
    No consulta ni expone contraseñas o hashes.
    """

    busqueda = request.GET.get("buscar", "").strip()
    estado = request.GET.get("estado", "").strip()

    perfiles = PerfilEmpleado.objects.select_related(
        "usuario"
    ).all()

    if busqueda:
        perfiles = perfiles.filter(
            Q(numero_empleado__icontains=busqueda)
            | Q(usuario__username__icontains=busqueda)
        )

    if estado == "pendiente":
        perfiles = perfiles.filter(
            debe_cambiar_password=True,
            usuario__is_active=True
        )

    elif estado == "actualizada":
        perfiles = perfiles.filter(
            debe_cambiar_password=False,
            usuario__is_active=True
        )

    elif estado == "desactivada":
        perfiles = perfiles.filter(
            usuario__is_active=False
        )

    elif estado:
        estado = ""

    total_cuentas = PerfilEmpleado.objects.count()

    cambios_pendientes = PerfilEmpleado.objects.filter(
        debe_cambiar_password=True,
        usuario__is_active=True
    ).count()

    contrasenas_actualizadas = PerfilEmpleado.objects.filter(
        debe_cambiar_password=False,
        usuario__is_active=True
    ).count()

    cuentas_desactivadas = PerfilEmpleado.objects.filter(
        usuario__is_active=False
    ).count()

    perfiles = perfiles.order_by("numero_empleado")

    paginador = Paginator(perfiles, 25)
    pagina = paginador.get_page(request.GET.get("page"))

    contexto = {
        "pagina": pagina,
        "busqueda": busqueda,
        "estado": estado,
        "total_cuentas": total_cuentas,
        "cambios_pendientes": cambios_pendientes,
        "contrasenas_actualizadas": contrasenas_actualizadas,
        "cuentas_desactivadas": cuentas_desactivadas,
    }

    return render(
        request,
        "dashboard/administracion_usuarios.html",
        contexto
    )
