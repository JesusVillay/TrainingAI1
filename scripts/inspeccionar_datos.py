
from pathlib import Path
import sys

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from services.mongodb.database import obtener_base_datos

db = obtener_base_datos()

print("\n========== IDENTIFICADORES TRAININGAI ==========")

# Revisar empleados
print("\nEMPLEADOS:")
for doc in db.empleados.find().limit(5):
    print({
        "numero_empleado": doc.get("numero_empleado"),
        "nombre": doc.get("nombre"),
        "antiguedad": doc.get("antiguedad")
    })

# Revisar cursos
print("\nCURSOS:")
for doc in db.cursos.find().limit(3):
    print({
        "curso_id": doc.get("curso_id"),
        "nombre": doc.get("nombre")
    })

# Revisar relaciones de capacitaciones
print("\nCAPACITACIONES:")
for doc in db.capacitaciones.find().limit(5):
    print({
        "empleado_id": doc.get("empleado_id"),
        "curso_id": doc.get("curso_id"),
        "asignacion_id": doc.get("asignacion_id")
    })

# Revisar evaluaciones
print("\nEVALUACIONES:")
for doc in db.evaluaciones.find().limit(3):
    print({
        "empleado_id": doc.get("empleado_id"),
        "curso_id": doc.get("curso_id"),
        "asignacion_id": doc.get("asignacion_id")
    })

# Comprobar referencias existentes
empleados_ids = set(db.empleados.distinct("numero_empleado"))
cursos_ids = set(db.cursos.distinct("curso_id"))

empleados_referenciados = set(
    db.capacitaciones.distinct("empleado_id")
)

cursos_referenciados = set(
    db.capacitaciones.distinct("curso_id")
)

print("\n========== VALIDACION ==========")

print("Empleados sin coincidencia:",
      len(empleados_referenciados - empleados_ids))

print("Cursos sin coincidencia:",
      len(cursos_referenciados - cursos_ids))

print("\n========== FIN DEL DIAGNOSTICO ==========")
