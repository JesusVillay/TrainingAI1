
import random
from datetime import date, datetime, timedelta


ESTADOS_PENDIENTES = {
    "pendiente",
    "en_progreso",
    "vencida",
}

PESO_PRIORIDAD = {
    "alta": 3,
    "media": 2,
    "baja": 1,
}


def convertir_fecha(valor):
    if isinstance(valor, datetime):
        return valor.date()

    if isinstance(valor, date):
        return valor

    if isinstance(valor, str):
        try:
            return datetime.fromisoformat(valor).date()
        except ValueError:
            return None

    return None


def convertir_horas(valor):
    try:
        return max(0.0, float(valor))
    except (TypeError, ValueError):
        return 0.0


def obtener_prioridad(valor):
    prioridad = str(valor or "media").strip().lower()
    return PESO_PRIORIDAD.get(prioridad, 2)


def preparar_cursos(cursos, asignaciones):
    catalogo = {
        str(c["curso_id"]): c
        for c in cursos
        if c.get("curso_id")
    }

    completados = {
        str(a.get("curso_id"))
        for a in asignaciones
        if str(a.get("estado", "")).lower() == "completada"
    }

    asignaciones_pendientes = {}

    for asignacion in asignaciones:
        curso_id = str(asignacion.get("curso_id", ""))
        estado = str(asignacion.get("estado", "")).lower()

        if curso_id and estado in ESTADOS_PENDIENTES:
            asignaciones_pendientes[curso_id] = asignacion

    incluidos = {}
    advertencias = []

    def agregar_curso(curso_id):
        if curso_id in completados or curso_id in incluidos:
            return

        curso = catalogo.get(curso_id)

        if not curso:
            advertencias.append(
                f"No se encontró el prerrequisito {curso_id}."
            )
            return

        if str(curso.get("estado", "activo")).lower() != "activo":
            advertencias.append(
                f"El curso {curso_id} no está disponible actualmente."
            )
            return

        asignacion = asignaciones_pendientes.get(curso_id)

        incluidos[curso_id] = {
            "curso_id": curso_id,
            "nombre": curso.get("nombre", curso_id),
            "duracion_horas": convertir_horas(
                curso.get("duracion_horas", 0)
            ),
            "prioridad": obtener_prioridad(
                curso.get("prioridad")
            ),
            "prioridad_texto": str(
                curso.get("prioridad", "media")
            ).capitalize(),
            "prerequisitos": [
                str(p)
                for p in curso.get("prerequisitos", [])
                if p
            ],
            "fecha_limite": convertir_fecha(
                (asignacion or {}).get("fecha_limite")
            ),
            "estado": str(
                (asignacion or {}).get("estado", "pendiente")
            ).lower(),
            "porcentaje_avance": (
                (asignacion or {}).get("porcentaje_avance", 0)
            ),
            "riesgo_incumplimiento": (
                (asignacion or {}).get("riesgo_incumplimiento", 0)
            ),
            "es_prerrequisito": asignacion is None,
        }

        for prerequisito in incluidos[curso_id]["prerequisitos"]:
            agregar_curso(prerequisito)

    for curso_id in asignaciones_pendientes:
        agregar_curso(curso_id)

    return list(incluidos.values()), completados, advertencias


def construir_calendario(
    cursos,
    orden,
    horas_semanales,
    fecha_inicio
):
    """
    Organiza los cursos en sesiones semanales.

    Un curso puede ocupar varias semanas.
    Los cursos dependientes comienzan después de que
    sus prerrequisitos hayan terminado.
    """
    por_id = {
        curso["curso_id"]: curso
        for curso in cursos
    }

    posicion = {
        curso_id: indice
        for indice, curso_id in enumerate(orden)
    }

    pendientes = set(por_id)
    finalizados = set()
    semana_finalizacion = {}
    calendario = {}

    while pendientes:
        disponibles = []

        for curso_id in pendientes:
            curso = por_id[curso_id]

            prerequisitos = [
                p for p in curso["prerequisitos"]
                if p in por_id
            ]

            if all(p in finalizados for p in prerequisitos):
                disponibles.append(curso_id)

        if not disponibles:
            return None, (
                "No se pudo completar la planificación. "
                "Existe una dependencia circular entre cursos."
            )

        disponibles.sort(
            key=lambda curso_id: posicion.get(
                curso_id, 999999
            )
        )

        curso_id = disponibles[0]
        curso = por_id[curso_id]

        prerequisitos = [
            p for p in curso["prerequisitos"]
            if p in semana_finalizacion
        ]

        semana = max(
            [
                semana_finalizacion[p]
                for p in prerequisitos
            ],
            default=0
        )

        horas_restantes = curso["duracion_horas"]

        if horas_restantes <= 0:
            return None, (
                f"El curso {curso['nombre']} "
                "no tiene una duración válida."
            )

        while horas_restantes > 0:
            if semana not in calendario:
                calendario[semana] = {
                    "horas": 0.0,
                    "cursos": []
                }

            espacio = (
                horas_semanales
                - calendario[semana]["horas"]
            )

            if espacio <= 0:
                semana += 1
                continue

            horas_sesion = min(
                horas_restantes,
                espacio
            )

            inicio_semana = fecha_inicio + timedelta(
                weeks=semana
            )

            fecha_fin_semana = inicio_semana + timedelta(
                days=6
            )

            fecha_limite = curso["fecha_limite"]

            retraso = 0

            if fecha_limite:
                retraso = max(
                    0,
                    (fecha_fin_semana - fecha_limite).days
                )

            sesion = {
                "curso_id": curso_id,
                "nombre": curso["nombre"],
                "duracion_horas": round(horas_sesion, 2),
                "horas_totales_curso": round(
                    curso["duracion_horas"], 2
                ),
                "prioridad": curso["prioridad_texto"],
                "fecha_limite": (
                    fecha_limite.strftime("%d/%m/%Y")
                    if fecha_limite else "Sin fecha límite"
                ),
                "fecha_programada": (
                    inicio_semana.strftime("%d/%m/%Y")
                ),
                "fecha_fin_semana": (
                    fecha_fin_semana.strftime("%d/%m/%Y")
                ),
                "semana": semana + 1,
                "retraso_dias": retraso,
                "estado": curso["estado"],
                "es_prerrequisito": curso["es_prerrequisito"],
            }

            calendario[semana]["cursos"].append(sesion)

            calendario[semana]["horas"] += horas_sesion

            horas_restantes -= horas_sesion

            if horas_restantes > 0:
                semana += 1

        semana_finalizacion[curso_id] = semana
        finalizados.add(curso_id)
        pendientes.remove(curso_id)

    resultado = []

    for numero_semana in sorted(calendario):
        datos = calendario[numero_semana]

        resultado.append({
            "numero_semana": numero_semana + 1,
            "fecha_inicio": (
                fecha_inicio + timedelta(
                    weeks=numero_semana
                )
            ).strftime("%d/%m/%Y"),
            "horas_programadas": round(
                datos["horas"], 2
            ),
            "horas_disponibles": round(
                horas_semanales, 2
            ),
            "cursos": datos["cursos"],
        })

    return resultado, None


def evaluar_calendario(calendario, horas_semanales):
    if calendario is None:
        return float("inf")

    costo = 0.0

    for semana in calendario:
        horas = semana["horas_programadas"]

        if horas > horas_semanales:
            costo += (
                horas - horas_semanales
            ) * 10000

        cursos_evaluados = {}

        for sesion in semana["cursos"]:
            curso_id = sesion["curso_id"]

            if curso_id not in cursos_evaluados:
                cursos_evaluados[curso_id] = sesion

        for curso in cursos_evaluados.values():
            prioridad = obtener_prioridad(
                curso["prioridad"]
            )

            retraso = curso["retraso_dias"]

            # Mayor penalización para cursos prioritarios vencidos.
            costo += retraso * prioridad * 15

            # Favorece la atención temprana de cursos prioritarios.
            costo += (
                (4 - prioridad)
                * semana["numero_semana"]
                * 3
            )

            # Penaliza calendarios demasiado extensos.
            costo += semana["numero_semana"] * 0.5

    return round(costo, 2)


def crear_poblacion(cursos, cantidad, generador):
    ids = [
        curso["curso_id"]
        for curso in cursos
    ]

    poblacion = []

    for _ in range(cantidad):
        individuo = ids.copy()
        generador.shuffle(individuo)
        poblacion.append(individuo)

    return poblacion


def cruzar(padre_a, padre_b, generador):
    if len(padre_a) < 2:
        return padre_a.copy()

    inicio, fin = sorted(
        generador.sample(
            range(len(padre_a)), 2
        )
    )

    hijo = [None] * len(padre_a)

    hijo[inicio:fin] = padre_a[inicio:fin]

    restantes = [
        gen
        for gen in padre_b
        if gen not in hijo
    ]

    indice = 0

    for posicion in range(len(hijo)):
        if hijo[posicion] is None:
            hijo[posicion] = restantes[indice]
            indice += 1

    return hijo


def mutar(
    individuo,
    generador,
    probabilidad=0.15
):
    if (
        len(individuo) > 1
        and generador.random() < probabilidad
    ):
        a, b = generador.sample(
            range(len(individuo)), 2
        )

        individuo[a], individuo[b] = (
            individuo[b],
            individuo[a]
        )

    return individuo


def optimizar_calendario(
    cursos,
    asignaciones,
    horas_semanales=8,
    generaciones=80,
    tamano_poblacion=40,
    semilla=42,
):
    try:
        horas_semanales = float(horas_semanales)
    except (TypeError, ValueError):
        return {
            "exito": False,
            "mensaje": "La capacidad semanal no es válida."
        }

    if horas_semanales <= 0:
        return {
            "exito": False,
            "mensaje": (
                "La capacidad semanal debe ser mayor que cero."
            )
        }

    cursos_preparados, completados, advertencias = (
        preparar_cursos(cursos, asignaciones)
    )

    if not cursos_preparados:
        return {
            "exito": False,
            "mensaje": (
                "No existen cursos pendientes para organizar."
            ),
            "advertencias": advertencias,
        }

    if any(
        curso["duracion_horas"] <= 0
        for curso in cursos_preparados
    ):
        return {
            "exito": False,
            "mensaje": (
                "Hay cursos sin una duración válida. "
                "Es necesario revisar su información."
            ),
            "advertencias": advertencias,
        }

    generador = random.Random(semilla)
    fecha_inicio = date.today()

    ids = [
        curso["curso_id"]
        for curso in cursos_preparados
    ]

    por_id = {
        curso["curso_id"]: curso
        for curso in cursos_preparados
    }

    for curso in cursos_preparados:
        for prerequisito in curso["prerequisitos"]:
            if (
                prerequisito not in por_id
                and prerequisito not in completados
            ):
                return {
                    "exito": False,
                    "mensaje": (
                        f"El curso {curso['nombre']} requiere "
                        f"el prerrequisito {prerequisito}, "
                        "que no está disponible."
                    ),
                    "advertencias": advertencias,
                }

    # Propuesta inicial: prioridad y fecha límite.
    orden_inicial = sorted(
        cursos_preparados,
        key=lambda curso: (
            -curso["prioridad"],
            curso["fecha_limite"] or date.max,
            curso["nombre"].lower()
        )
    )

    orden_inicial_ids = [
        curso["curso_id"]
        for curso in orden_inicial
    ]

    calendario_inicial, error = construir_calendario(
        cursos_preparados,
        orden_inicial_ids,
        horas_semanales,
        fecha_inicio
    )

    if error:
        return {
            "exito": False,
            "mensaje": error,
            "advertencias": advertencias,
        }

    costo_inicial = evaluar_calendario(
        calendario_inicial,
        horas_semanales
    )

    poblacion = crear_poblacion(
        cursos_preparados,
        max(4, tamano_poblacion),
        generador
    )

    poblacion[0] = orden_inicial_ids.copy()

    mejor_calendario = None
    mejor_costo = float("inf")
    historial = []

    for generacion in range(max(1, generaciones)):
        evaluados = []

        for individuo in poblacion:
            calendario, error = construir_calendario(
                cursos_preparados,
                individuo,
                horas_semanales,
                fecha_inicio
            )

            costo = evaluar_calendario(
                calendario,
                horas_semanales
            )

            evaluados.append((
                costo,
                individuo,
                calendario
            ))

            if costo < mejor_costo:
                mejor_costo = costo
                mejor_calendario = calendario

        evaluados.sort(key=lambda elemento: elemento[0])

        historial.append({
            "generacion": generacion + 1,
            "costo": round(
                evaluados[0][0], 2
            ),
        })

        cantidad_elite = min(
            2, len(evaluados)
        )

        nueva_poblacion = [
            evaluados[i][1].copy()
            for i in range(cantidad_elite)
        ]

        while len(nueva_poblacion) < len(poblacion):
            grupo = evaluados[
                :max(2, len(evaluados) // 2)
            ]

            padre_a = generador.choice(grupo)[1]
            padre_b = generador.choice(grupo)[1]

            hijo = cruzar(
                padre_a,
                padre_b,
                generador
            )

            hijo = mutar(
                hijo,
                generador
            )

            nueva_poblacion.append(hijo)

        poblacion = nueva_poblacion

    costo_optimizado = mejor_costo

    mejora = 0.0

    if costo_inicial > 0:
        mejora = max(
            0.0,
            (
                (costo_inicial - costo_optimizado)
                / costo_inicial
            ) * 100
        )

    total_horas = sum(
        curso["duracion_horas"]
        for curso in cursos_preparados
    )

    total_sesiones = sum(
        len(semana["cursos"])
        for semana in mejor_calendario
    )

    total_dias_retraso = sum(
        curso["retraso_dias"]
        for semana in mejor_calendario
        for curso in semana["cursos"]
    )

    return {
        "exito": True,
        "calendario_inicial": calendario_inicial,
        "calendario_optimizado": mejor_calendario,
        "costo_inicial": costo_inicial,
        "costo_optimizado": round(
            costo_optimizado, 2
        ),
        "mejora_porcentaje": round(
            mejora, 2
        ),
        "total_cursos": len(cursos_preparados),
        "total_sesiones": total_sesiones,
        "total_horas": round(
            total_horas, 2
        ),
        "horas_semanales": horas_semanales,
        "total_semanas": len(
            mejor_calendario
        ),
        "total_dias_retraso": total_dias_retraso,
        "historial_generaciones": historial,
        "advertencias": advertencias,
    }
