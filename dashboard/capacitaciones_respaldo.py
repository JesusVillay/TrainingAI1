def capacitaciones(request):
    from datetime import datetime

    db = obtener_base_datos()
    mensaje = ""
    tipo_mensaje = "exito"

    # Actualizar una capacitación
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
                mensaje = "No se recibió el identificador de la capacitación."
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
                    mensaje = "La capacitación se actualizó correctamente."
                else:
                    mensaje = "No se encontró la capacitación solicitada."
                    tipo_mensaje = "error"

    # Búsqueda y filtros
    busqueda = request.GET.get("q", "").strip()
    estado_filtro = request.GET.get("estado", "").strip()

    filtro = {}

    if busqueda:
        expresion = re.escape(busqueda)

        empleados_encontrados = db.empleados.find(
            {
                "$or": [
                    {"numero_empleado": {"$regex": expresion, "$options": "i"}},
                    {"nombre": {"$regex": expresion, "$options": "i"}},
                    {"apellido": {"$regex": expresion, "$options": "i"}}
                ]
            },
            {"numero_empleado": 1, "_id": 0}
        )

        cursos_encontrados = db.cursos.find(
            {
                "$or": [
                    {"curso_id": {"$regex": expresion, "$options": "i"}},
                    {"nombre": {"$regex": expresion, "$options": "i"}}
                ]
            },
            {"curso_id": 1, "_id": 0}
        )

        ids_empleados = [
            x["numero_empleado"] for x in empleados_encontrados
        ]

        ids_cursos = [
            x["curso_id"] for x in cursos_encontrados
        ]

        condiciones = [
            {"asignacion_id": {"$regex": expresion, "$options": "i"}},
            {"empleado_id": {"$regex": expresion, "$options": "i"}},
            {"curso_id": {"$regex": expresion, "$options": "i"}}
        ]

        if ids_empleados:
            condiciones.append({"empleado_id": {"$in": ids_empleados}})

        if ids_cursos:
            condiciones.append({"curso_id": {"$in": ids_cursos}})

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

    # Totales generales
    total_capacitaciones = db.capacitaciones.count_documents({})
    total_completadas = db.capacitaciones.count_documents(
        {"estado": "completada"}
    )
    total_en_progreso = db.capacitaciones.count_documents(
        {"estado": "en_progreso"}
    )
    total_pendientes = db.capacitaciones.count_documents(
        {"estado": "pendiente"}
    )
    total_vencidas = db.capacitaciones.count_documents(
        {"estado": "vencida"}
    )

    # Paginación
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

    # Obtener nombres de empleados y cursos de esta página
    empleados_ids = list({
        x.get("empleado_id") for x in registros
        if x.get("empleado_id")
    })

    cursos_ids = list({
        x.get("curso_id") for x in registros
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
        empleado = empleados.get(registro.get("empleado_id"), {})
        curso = cursos_catalogo.get(registro.get("curso_id"), {})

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
            min(100, int(registro.get("porcentaje_avance", 0) or 0))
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