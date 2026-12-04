
import sys
import os
from collections import Counter

# Configurar la ruta principal del proyecto
RUTA_PROYECTO = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
sys.path.insert(0, RUTA_PROYECTO)

from services.mongodb.database import obtener_base_datos

db = obtener_base_datos()

print("\n======================================")
print("       REDUCCION DE TRAININGAI")
print("======================================")

# Obtener los cursos existentes
cursos = list(
    db.cursos.find({}, {"_id": 0, "curso_id": 1, "nombre": 1})
)

# Contar el uso de cada curso
uso_cursos = Counter()

for registro in db.capacitaciones.find({}, {"curso_id": 1}):
    if registro.get("curso_id"):
        uso_cursos[registro["curso_id"]] += 1

for registro in db.evaluaciones.find({}, {"curso_id": 1}):
    if registro.get("curso_id"):
        uso_cursos[registro["curso_id"]] += 1

# Ordenar cursos por actividad, de mayor a menor
cursos_ordenados = sorted(
    cursos,
    key=lambda curso: (
        -uso_cursos[curso["curso_id"]],
        curso["curso_id"]
    )
)

# Seleccionar los 200 cursos más utilizados
cursos_conservar = cursos_ordenados[:200]

ids_conservar = [
    curso["curso_id"]
    for curso in cursos_conservar
]

# Mostrar resumen antes de modificar
total_empleados = db.empleados.count_documents({})
total_cursos = db.cursos.count_documents({})
total_capacitaciones = db.capacitaciones.count_documents({})
total_evaluaciones = db.evaluaciones.count_documents({})

capacitaciones_eliminar = db.capacitaciones.count_documents({
    "curso_id": {"$nin": ids_conservar}
})

evaluaciones_eliminar = db.evaluaciones.count_documents({
    "curso_id": {"$nin": ids_conservar}
})

print("\nRESUMEN ANTES DE LA REDUCCION")
print("--------------------------------------")
print("Empleados:", total_empleados)
print("Cursos actuales:", total_cursos)
print("Cursos que se conservaran:", len(ids_conservar))
print("Cursos que se eliminaran:", total_cursos - len(ids_conservar))
print("Capacitaciones que se eliminaran:", capacitaciones_eliminar)
print("Evaluaciones que se eliminaran:", evaluaciones_eliminar)

print("\nLos 10 primeros cursos seleccionados:")
for curso in cursos_conservar[:10]:
    print(
        curso["curso_id"],
        "-",
        curso.get("nombre", "Sin nombre"),
        "- Actividad:",
        uso_cursos[curso["curso_id"]]
    )

# Solo modificar la base cuando se use --confirmar
if "--confirmar" not in sys.argv:
    print("\nMODO DE PRUEBA")
    print("No se elimino ningun documento.")
    print("Revisa el resumen antes de confirmar.")
    sys.exit()

print("\nIniciando reduccion...")

# Eliminar capacitaciones de cursos no seleccionados
resultado_capacitaciones = db.capacitaciones.delete_many({
    "curso_id": {"$nin": ids_conservar}
})

# Eliminar evaluaciones de cursos no seleccionados
resultado_evaluaciones = db.evaluaciones.delete_many({
    "curso_id": {"$nin": ids_conservar}
})

# Eliminar cursos no seleccionados
resultado_cursos = db.cursos.delete_many({
    "curso_id": {"$nin": ids_conservar}
})

print("\n======================================")
print("       REDUCCION TERMINADA")
print("======================================")

print("Cursos eliminados:", resultado_cursos.deleted_count)
print("Capacitaciones eliminadas:", resultado_capacitaciones.deleted_count)
print("Evaluaciones eliminadas:", resultado_evaluaciones.deleted_count)

print("\nDATOS FINALES")
print("--------------------------------------")
print("Empleados:", db.empleados.count_documents({}))
print("Cursos:", db.cursos.count_documents({}))
print("Capacitaciones:", db.capacitaciones.count_documents({}))
print("Evaluaciones:", db.evaluaciones.count_documents({}))

print("\nProceso terminado correctamente.")
