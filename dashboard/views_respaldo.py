
from django.shortcuts import render, redirect
from django.http import Http404
from services.mongodb.database import obtener_base_datos
from math import ceil
import re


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
        0, total_capacitaciones - capacitaciones_clasificadas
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

    datos_estados = {
        "labels": [
            "Completadas", "Vencidas", "En progreso",
            "Pendientes", "Otras"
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
        "labels": [str(item["_id"]) for item in departamentos],
        "valores": [item["total"] for item in departamentos]
    }

    datos_categorias = {
        "labels": [str(item["_id"]) for item in categorias],
        "valores": [item["total"] for item in categorias]
    }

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
    }

    return render(request, "dashboard/inicio.html", contexto)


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
                for x in request.POST.get("prerequisitos", "").split(",")
                if x.strip()
            ]

            try:
                duracion_horas = int(request.POST.get("duracion_horas", 0))
            except ValueError:
                duracion_horas = 0

            if not nombre or not categoria or duracion_horas <= 0:
                mensaje = "Completa los campos obligatorios y verifica la duración."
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
                        mensaje = "No se encontró el curso que intentas editar."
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
                    mensaje = f"Curso registrado correctamente con ID {nuevo_id}."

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

    # Búsqueda y filtros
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
