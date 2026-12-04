
import heapq
from itertools import count


def buscar_ruta_optima(
    cursos,
    curso_objetivo,
    cursos_completados=None
):
    """
    Busca mediante A* una secuencia válida de capacitación.

    Considera obligatorios todos los prerrequisitos.
    Utiliza la duración de los cursos como costo.
    No recomienda cursos completados.
    """

    cursos_completados = set(cursos_completados or [])

    catalogo = {
        curso.get("curso_id"): curso
        for curso in cursos
        if curso.get("curso_id")
    }

    resultado_base = {
        "ruta": [],
        "duracion_total": 0,
        "prerrequisitos_faltantes": [],
        "objetivo_completado": False,
        "nodos_expandidos": 0,
        "algoritmo": "A*"
    }

    if curso_objetivo not in catalogo:
        return {
            **resultado_base,
            "exito": False,
            "mensaje": "El curso seleccionado no existe."
        }

    if curso_objetivo in cursos_completados:
        return {
            **resultado_base,
            "exito": True,
            "objetivo_completado": True,
            "mensaje": "El empleado ya completó este curso."
        }

    # Obtener todos los cursos necesarios para alcanzar
    # el objetivo, respetando los prerrequisitos.
    necesarios = set()
    faltantes = set()
    visitando = set()
    visitados = set()
    ciclo = False

    def obtener_prerrequisitos(curso_id):
        nonlocal ciclo

        if curso_id in cursos_completados:
            return

        if curso_id in visitando:
            ciclo = True
            return

        if curso_id in visitados:
            return

        curso = catalogo.get(curso_id)

        if curso is None:
            faltantes.add(curso_id)
            return

        visitando.add(curso_id)
        necesarios.add(curso_id)

        for prerequisito in curso.get("prerequisitos", []):
            if prerequisito in cursos_completados:
                continue

            if prerequisito not in catalogo:
                faltantes.add(prerequisito)
                continue

            obtener_prerrequisitos(prerequisito)

        visitando.remove(curso_id)
        visitados.add(curso_id)

    obtener_prerrequisitos(curso_objetivo)

    if faltantes:
        return {
            **resultado_base,
            "exito": False,
            "mensaje": (
                "Hay prerrequisitos que no existen "
                "en el catálogo."
            ),
            "prerrequisitos_faltantes": sorted(faltantes)
        }

    if ciclo:
        return {
            **resultado_base,
            "exito": False,
            "mensaje": "Se detectó un ciclo en los prerrequisitos."
        }

    # Obtener la duración de cada curso.
    costos = {}

    try:
        for curso_id in necesarios:
            duracion = float(
                catalogo[curso_id].get("duracion_horas", 0) or 0
            )

            if duracion < 0:
                raise ValueError

            costos[curso_id] = duracion

    except (ValueError, TypeError):
        return {
            **resultado_base,
            "exito": False,
            "mensaje": "Existe una duración de curso no válida."
        }

    # Estado inicial: cursos que el empleado ya completó.
    estado_inicial = frozenset(cursos_completados)

    # Heurística: suma de las horas de los cursos
    # necesarios que todavía no se han completado.
    def heuristica(estado):
        return sum(
            costos[curso_id]
            for curso_id in necesarios
            if curso_id not in estado
        )

    # Cola de prioridad A*:
    # f(n) = g(n) + h(n)
    contador = count()

    frontera = [
        (
            heuristica(estado_inicial),
            heuristica(estado_inicial),
            0,
            next(contador),
            estado_inicial
        )
    ]

    mejores_costos = {
        estado_inicial: 0
    }

    padres = {}
    nodos_expandidos = 0
    estado_final = None

    while frontera:
        _, _, costo_actual, _, estado = heapq.heappop(frontera)

        if costo_actual > mejores_costos.get(estado, float("inf")):
            continue

        nodos_expandidos += 1

        # Objetivo alcanzado.
        if curso_objetivo in estado:
            estado_final = estado
            break

        # Solo se pueden tomar cursos cuyos prerrequisitos
        # ya estén completados.
        disponibles = []

        for curso_id in necesarios:
            if curso_id in estado:
                continue

            prerequisitos = set(
                catalogo[curso_id].get("prerequisitos", [])
            )

            if prerequisitos.issubset(estado):
                disponibles.append(curso_id)

        # Priorizar cursos de menor duración.
        disponibles.sort(
            key=lambda curso_id: (
                costos[curso_id],
                catalogo[curso_id].get("nombre", "")
            )
        )

        for curso_id in disponibles:
            nuevo_estado = frozenset(
                set(estado) | {curso_id}
            )

            nuevo_costo = costo_actual + costos[curso_id]

            if nuevo_costo >= mejores_costos.get(
                nuevo_estado, float("inf")
            ):
                continue

            mejores_costos[nuevo_estado] = nuevo_costo
            padres[nuevo_estado] = (estado, curso_id)

            h = heuristica(nuevo_estado)
            f = nuevo_costo + h

            heapq.heappush(
                frontera,
                (
                    f,
                    h,
                    nuevo_costo,
                    next(contador),
                    nuevo_estado
                )
            )

    if estado_final is None:
        return {
            **resultado_base,
            "exito": False,
            "mensaje": (
                "No fue posible encontrar una secuencia "
                "que cumpla todos los prerrequisitos."
            ),
            "nodos_expandidos": nodos_expandidos
        }

    # Reconstruir la secuencia encontrada por A*.
    ruta_ids = []
    estado = estado_final

    while estado != estado_inicial:
        estado_anterior, curso_id = padres[estado]
        ruta_ids.append(curso_id)
        estado = estado_anterior

    ruta_ids.reverse()

    ruta = [
        catalogo[curso_id]
        for curso_id in ruta_ids
    ]

    duracion_total = sum(
        costos[curso_id]
        for curso_id in ruta_ids
    )

    return {
        "exito": True,
        "mensaje": "Ruta óptima de capacitación encontrada.",
        "ruta": ruta,
        "duracion_total": duracion_total,
        "prerrequisitos_faltantes": [],
        "objetivo_completado": False,
        "nodos_expandidos": nodos_expandidos,
        "algoritmo": "A*"
    }
