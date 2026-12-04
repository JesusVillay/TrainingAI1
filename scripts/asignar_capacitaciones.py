
import os
import sys
import random
import unicodedata
from datetime import datetime, timedelta

RUTA_PROYECTO = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
sys.path.insert(0, RUTA_PROYECTO)

from services.mongodb.database import obtener_base_datos


# ==========================================
# CONFIGURACION
# ==========================================

random.seed(20261201)

FECHA_ACTUAL = datetime.now()

MIN_CAPACITACIONES = 5
MAX_CAPACITACIONES = 8

MAPA_DEPARTAMENTOS = {
    "administracion": [
        "Administracion", "Normatividad", "Productividad"
    ],
    "calidad": [
        "Calidad", "Procesos", "Seguridad"
    ],
    "finanzas": [
        "Administracion", "Productividad", "Normatividad"
    ],
    "logistica": [
        "Operaciones", "Procesos", "Seguridad"
    ],
    "mantenimiento": [
        "Operaciones", "Seguridad", "Tecnologia"
    ],
    "marketing": [
        "Comunicacion", "Desarrollo Profesional", "Productividad"
    ],
    "operaciones": [
        "Operaciones", "Procesos", "Calidad"
    ],
    "produccion": [
        "Procesos", "Calidad", "Seguridad"
    ],
    "recursos humanos": [
        "Liderazgo", "Comunicacion", "Desarrollo Profesional"
    ],
    "seguridad industrial": [
        "Seguridad", "Normatividad", "Procesos"
    ],
    "sistemas": [
        "Tecnologia", "Seguridad", "Desarrollo Profesional"
    ],
    "ventas": [
        "Comunicacion", "Liderazgo", "Productividad"
    ]
}


def normalizar(texto):
    texto = str(texto or "").strip().lower()
    texto = unicodedata.normalize("NFD", texto)

    return "".join(
        caracter for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )


def crear_asignacion(empleado, curso):
    numero = empleado["numero_empleado"]
    curso_id = curso["curso_id"]

    fecha_asignacion = FECHA_ACTUAL - timedelta(
        days=random.randint(10, 120)
    )

    plazo = random.randint(30, 75)
    fecha_limite = fecha_asignacion + timedelta(days=plazo)

    dias_restantes = (fecha_limite - FECHA_ACTUAL).days

    fecha_completado = None

    if dias_restantes < 0:
        estado = random.choices(
            ["completada", "vencida"],
            weights=[65, 35]
        )[0]

        if estado == "completada":
            porcentaje = 100
            fecha_completado = fecha_limite - timedelta(
                days=random.randint(1, 10)
            )
        else:
            porcentaje = random.choice(
                [0, 10, 20, 35, 50, 60]
            )

    else:
        estado = random.choices(
            ["pendiente", "en_progreso", "completada"],
            weights=[25, 60, 15]
        )[0]

        if estado == "completada":
            porcentaje = 100
            fecha_completado = FECHA_ACTUAL - timedelta(
                days=random.randint(0, 5)
            )
        elif estado == "en_progreso":
            porcentaje = random.choice(
                [20, 30, 40, 50, 60, 70, 80]
            )
        else:
            porcentaje = 0

    return {
        "asignacion_id": f"ASG-{numero}-{curso_id}",
        "empleado_id": numero,
        "curso_id": curso_id,
        "fecha_asignacion": fecha_asignacion,
        "fecha_limite": fecha_limite,
        "fecha_completado": fecha_completado,
        "dias_para_vencimiento": dias_restantes,
        "estado": estado,
        "porcentaje_avance": porcentaje,
        "reprogramaciones": random.randint(0, 2),
        "riesgo_incumplimiento": (
            1 if estado == "vencida" else 0
        ),
        "origen": "asignacion_por_departamento"
    }


# ==========================================
# CONEXION
# ==========================================

db = obtener_base_datos()

coleccion_empleados = db.empleados
coleccion_cursos = db.cursos
coleccion_capacitaciones = db.capacitaciones

empleados = list(
    coleccion_empleados.find({
        "numero_empleado": {"$exists": True}
    })
)

cursos = list(
    coleccion_cursos.find({
        "curso_id": {"$exists": True}
    })
)

print("\n========== ASIGNACION DE CAPACITACIONES ==========")
print("Empleados encontrados:", len(empleados))
print("Cursos disponibles:", len(cursos))
print(
    "Asignaciones existentes:",
    coleccion_capacitaciones.count_documents({})
)

if not empleados or not cursos:
    print("\nNo hay empleados o cursos disponibles.")
    sys.exit(1)


# ==========================================
# ORGANIZAR CURSOS POR CATEGORIA
# ==========================================

cursos_por_categoria = {}

for curso in cursos:
    categoria = normalizar(curso.get("categoria"))

    cursos_por_categoria.setdefault(
        categoria, []
    ).append(curso)


# ==========================================
# CONSULTAR ASIGNACIONES EXISTENTES
# ==========================================

asignaciones_existentes = {}
ids_asignacion_existentes = set()

for asignacion in coleccion_capacitaciones.find(
    {},
    {
        "empleado_id": 1,
        "curso_id": 1,
        "asignacion_id": 1,
        "_id": 0
    }
):
    empleado_id = asignacion.get("empleado_id")
    curso_id = asignacion.get("curso_id")
    asignacion_id = asignacion.get("asignacion_id")

    if empleado_id:
        asignaciones_existentes.setdefault(
            empleado_id, set()
        )

        if curso_id:
            asignaciones_existentes[empleado_id].add(
                curso_id
            )

    if asignacion_id:
        ids_asignacion_existentes.add(asignacion_id)


# ==========================================
# PREPARAR NUEVAS ASIGNACIONES
# ==========================================

nuevas_asignaciones = []

empleados_sin_cursos = 0
empleados_que_necesitan_asignaciones = 0
empleados_sin_cambios = 0
empleados_excluidos = 0
empleados_sin_departamento = 0
empleados_con_cursos_insuficientes = 0

for empleado in empleados:

    numero = str(empleado["numero_empleado"]).strip()

    # Excluir registros de prueba
    if numero.upper().startswith("TEST"):
        empleados_excluidos += 1
        continue

    departamento = normalizar(
        empleado.get("departamento")
    )

    cursos_actuales = asignaciones_existentes.get(
        numero, set()
    )

    cantidad_actual = len(cursos_actuales)

    if cantidad_actual == 0:
        empleados_sin_cursos += 1

    # No modificar empleados que ya tienen 5 o más.
    # Tampoco eliminar sus asignaciones si superan 8.
    if cantidad_actual >= MIN_CAPACITACIONES:
        empleados_sin_cambios += 1
        continue

    categorias = MAPA_DEPARTAMENTOS.get(
        departamento
    )

    if not categorias:
        empleados_sin_departamento += 1
        continue

    cursos_recomendados = []

    for categoria in categorias:
        clave = normalizar(categoria)

        cursos_recomendados.extend(
            cursos_por_categoria.get(clave, [])
        )

    # Eliminar cursos ya asignados y duplicados
    cursos_unicos = {}

    for curso in cursos_recomendados:
        curso_id = curso.get("curso_id")

        if curso_id and curso_id not in cursos_actuales:
            cursos_unicos[curso_id] = curso

    disponibles = list(cursos_unicos.values())

    # Los empleados sin cursos reciben entre 5 y 8.
    # Los que ya tienen entre 1 y 4 llegan a 5.
    if cantidad_actual == 0:
        objetivo = random.randint(
            MIN_CAPACITACIONES,
            MAX_CAPACITACIONES
        )
    else:
        objetivo = MIN_CAPACITACIONES

    faltantes = objetivo - cantidad_actual

    if len(disponibles) < faltantes:
        empleados_con_cursos_insuficientes += 1
        faltantes = len(disponibles)

    seleccionados = random.sample(
        disponibles,
        faltantes
    )

    for curso in seleccionados:
        nueva = crear_asignacion(empleado, curso)

        if nueva["asignacion_id"] in ids_asignacion_existentes:
            continue

        nuevas_asignaciones.append(nueva)
        ids_asignacion_existentes.add(
            nueva["asignacion_id"]
        )

    empleados_que_necesitan_asignaciones += 1


# ==========================================
# RESULTADO DE SIMULACION
# ==========================================

print("\n========== RESULTADO DE SIMULACION ==========")

print("Empleados sin cursos:", empleados_sin_cursos)

print(
    "Empleados que necesitan asignaciones:",
    empleados_que_necesitan_asignaciones
)

print(
    "Empleados sin cambios:",
    empleados_sin_cambios
)

print("Empleados excluidos:", empleados_excluidos)

print(
    "Empleados sin departamento reconocido:",
    empleados_sin_departamento
)

print(
    "Empleados con cursos insuficientes:",
    empleados_con_cursos_insuficientes
)

print(
    "Nuevas asignaciones preparadas:",
    len(nuevas_asignaciones)
)

print("\nEjemplos de nuevas asignaciones:")

for asignacion in nuevas_asignaciones[:15]:
    print(
        asignacion["empleado_id"],
        "->",
        asignacion["curso_id"],
        "|",
        asignacion["estado"]
    )


# ==========================================
# CONFIRMAR O SIMULAR
# ==========================================

if "--confirmar" not in sys.argv:
    print("\nSIMULACION TERMINADA.")
    print("No se modifico la base de datos.")
    print(
        "\nPara guardar las asignaciones ejecuta:"
    )
    print(
        "python scripts\\asignar_capacitaciones.py --confirmar"
    )
    sys.exit(0)


# ==========================================
# GUARDAR EN MONGODB
# ==========================================

if nuevas_asignaciones:
    resultado = coleccion_capacitaciones.insert_many(
        nuevas_asignaciones,
        ordered=False
    )

    print("\n========== PROCESO TERMINADO ==========")
    print(
        "Asignaciones insertadas:",
        len(resultado.inserted_ids)
    )
else:
    print("\nNo se necesitan nuevas asignaciones.")

print(
    "Total de capacitaciones:",
    coleccion_capacitaciones.count_documents({})
)

print(
    "Total de empleados:",
    coleccion_empleados.count_documents({})
)

print("\nLas evaluaciones existentes no fueron modificadas.")
