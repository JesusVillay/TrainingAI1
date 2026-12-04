
from collections import deque


def buscar_ruta_capacitacion(
    cursos,
    curso_objetivo,
    cursos_completados=None
):
    """
    Organiza una secuencia de capacitación mediante
    un recorrido por niveles.

    Respeta los prerrequisitos obligatorios.
    Excluye los cursos completados.
    Comprueba ciclos y prerrequisitos inexistentes.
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
        "algoritmo": "BFS",
    }

    if curso_objetivo not in catalogo:
        return {
            **resultado_base,
            "exito": False,
            "mensaje": "El curso seleccionado no existe.",
        }

    if curso_objetivo in cursos_completados:
        return {
            **resultado_base,
            "exito": True,
            "objetivo_completado": True,
            "mensaje": "El empleado ya completó este curso.",
        }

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

        for prerequisito in curso.get("prerequisitos", []) or []:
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
                "en el catálogo de capacitación."
            ),
            "prerrequisitos_faltantes": sorted(faltantes),
        }

    if ciclo:
        return {
            **resultado_base,
            "exito": False,
            "mensaje": (
                "Se detectó una dependencia circular "
                "entre los cursos."
            ),
        }

    # Validar las duraciones.
    costos = {}

    try:
        for curso_id in necesarios:
            duracion = float(
                catalogo[curso_id].get("duracion_horas", 0) or 0
            )

            if duracion < 0:
                raise ValueError

            costos[curso_id] = duracion

    except (TypeError, ValueError):
        return {
            **resultado_base,
            "exito": False,
            "mensaje": "Existe una duración de curso no válida.",
        }

    # Construir las dependencias entre los cursos pendientes.
    grados_entrada = {}
    dependientes = {curso_id: [] for curso_id in necesarios}

    for curso_id in necesarios:
        prerequisitos = [
            prerequisito
            for prerequisito in (
                catalogo[curso_id].get("prerequisitos", []) or []
            )
            if prerequisito in necesarios
        ]

        grados_entrada[curso_id] = len(prerequisitos)

        for prerequisito in prerequisitos:
            dependientes[prerequisito].append(curso_id)

    # Ordenar los cursos disponibles de forma determinista.
    def clave_curso(curso_id):
        return (
            catalogo[curso_id].get("nombre", "").lower(),
            curso_id,
        )

    disponibles = sorted(
        [
            curso_id
            for curso_id, grado in grados_entrada.items()
            if grado == 0
        ],
        key=clave_curso,
    )

    cola = deque(disponibles)
    ruta_ids = []
    nodos_expandidos = 0

    # Recorrido por niveles: primero los cursos sin
    # dependencias pendientes y después los siguientes.
    while cola:
        curso_id = cola.popleft()

        ruta_ids.append(curso_id)
        nodos_expandidos += 1

        siguientes = sorted(
            dependientes[curso_id],
            key=clave_curso,
        )

        for siguiente in siguientes:
            grados_entrada[siguiente] -= 1

            if grados_entrada[siguiente] == 0:
                cola.append(siguiente)

    # Si no se procesaron todos los cursos existe un ciclo.
    if len(ruta_ids) != len(necesarios):
        return {
            **resultado_base,
            "exito": False,
            "mensaje": (
                "No fue posible organizar los cursos "
                "debido a dependencias circulares."
            ),
            "nodos_expandidos": nodos_expandidos,
        }

    ruta = [
        catalogo[curso_id]
        for curso_id in ruta_ids
    ]

    duracion_total = round(
        sum(costos[curso_id] for curso_id in ruta_ids),
        2,
    )

    return {
        **resultado_base,
        "exito": True,
        "mensaje": "Secuencia de capacitación generada correctamente.",
        "ruta": ruta,
        "duracion_total": duracion_total,
        "nodos_expandidos": nodos_expandidos,
    }
