
import sys
import os

# Agregar la carpeta principal del proyecto a las rutas de Python
RUTA_PROYECTO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RUTA_PROYECTO)

from services.mongodb.database import obtener_base_datos
from datetime import datetime
import json


def convertir_fecha(valor):
    if isinstance(valor, datetime):
        return valor.isoformat()
    return valor


db = obtener_base_datos()

RUTA_RESPALDOS = os.path.join(RUTA_PROYECTO, "respaldos")
os.makedirs(RUTA_RESPALDOS, exist_ok=True)

colecciones = [
    "cursos",
    "capacitaciones",
    "evaluaciones"
]

fecha = datetime.now().strftime("%Y%m%d_%H%M%S")

for nombre in colecciones:
    documentos = list(db[nombre].find({}, {"_id": 0}))

    archivo = os.path.join(
        RUTA_RESPALDOS,
        f"{nombre}_{fecha}.json"
    )

    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(
            documentos,
            f,
            ensure_ascii=False,
            indent=4,
            default=convertir_fecha
        )

    print(f"[RESPALDADO] {nombre}: {len(documentos)} documentos")

print("\nRespaldo terminado correctamente.")
print(f"Ubicacion: {RUTA_RESPALDOS}")
