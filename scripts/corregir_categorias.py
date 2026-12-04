
import os
import sys
import re
import unicodedata
from datetime import datetime
from bson.json_util import dumps

RUTA_PROYECTO = os.path.dirname(
    os.path.dirname(os.path.abspath(__file__))
)
sys.path.insert(0, RUTA_PROYECTO)

from services.mongodb.database import obtener_base_datos


# ==========================================
# NORMALIZAR TEXTO
# ==========================================

def normalizar(texto):
    texto = str(texto or "").lower().strip()
    texto = unicodedata.normalize("NFD", texto)

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return re.sub(r"\s+", " ", texto)


# ==========================================
# CLASIFICAR CURSOS POR SU NOMBRE
# ==========================================

def determinar_categoria(nombre):
    nombre = normalizar(nombre)

    reglas = [
        (
            [
                "primeros auxilios",
                "seguridad industrial",
                "prevencion de riesgos",
                "equipo de proteccion",
                "proteccion ambiental",
                "higiene industrial",
                "proteccion civil"
            ],
            "Seguridad"
        ),

        (
            [
                "ciberseguridad",
                "proteccion de datos",
                "analisis de datos",
                "transformacion digital"
            ],
            "Tecnologia"
        ),

        (
            [
                "mantenimiento preventivo",
                "manejo de maquinaria"
            ],
            "Operaciones"
        ),

        (
            [
                "calidad en procesos",
                "auditoria interna",
                "control de calidad"
            ],
            "Calidad"
        ),

        (
            [
                "normativa laboral",
                "induccion empresarial",
                "cumplimiento normativo"
            ],
            "Normatividad"
        ),

        (
            [
                "gestion documental",
                "administracion empresarial",
                "excel"
            ],
            "Administracion"
        ),

        (
            [
                "gestion de proyectos",
                "mejora de procesos"
            ],
            "Procesos"
        ),

        (
            [
                "atencion al cliente",
                "comunicacion efectiva"
            ],
            "Comunicacion"
        ),

        (
            [
                "liderazgo",
                "direccion de equipos",
                "manejo de conflictos"
            ],
            "Liderazgo"
        ),

        (
            [
                "administracion del tiempo",
                "gestion del tiempo",
                "productividad"
            ],
            "Productividad"
        ),

        (
            [
                "trabajo en equipo",
                "etica profesional",
                "innovacion empresarial",
                "desarrollo profesional"
            ],
            "Desarrollo Profesional"
        )
    ]

    for palabras, categoria in reglas:
        if any(palabra in nombre for palabra in palabras):
            return categoria

    return None


# ==========================================
# CONEXION A MONGODB
# ==========================================

db = obtener_base_datos()
coleccion = db.cursos

cursos = list(
    coleccion.find(
        {"curso_id": {"$exists": True}},
        {
            "_id": 0,
            "curso_id": 1,
            "nombre": 1,
            "categoria": 1
        }
    ).sort("curso_id", 1)
)

print("\n========== CORRECCION DE CATEGORIAS ==========")
print("Cursos encontrados:", len(cursos))

if not cursos:
    print("No se encontraron cursos.")
    sys.exit(1)


# ==========================================
# PREPARAR CAMBIOS
# ==========================================

cambios = []
sin_clasificar = []

for curso in cursos:
    curso_id = curso.get("curso_id")
    nombre = curso.get("nombre", "")
    categoria_actual = curso.get("categoria", "")

    categoria_nueva = determinar_categoria(nombre)

    if categoria_nueva is None:
        sin_clasificar.append({
            "curso_id": curso_id,
            "nombre": nombre,
            "categoria_actual": categoria_actual
        })
        continue

    if normalizar(categoria_actual) != normalizar(categoria_nueva):
        cambios.append({
            "curso_id": curso_id,
            "nombre": nombre,
            "anterior": categoria_actual,
            "nueva": categoria_nueva
        })


# ==========================================
# MOSTRAR CAMBIOS
# ==========================================

print("\n========== CAMBIOS PROPUESTOS ==========")

for cambio in cambios:
    print(
        cambio["curso_id"],
        "|",
        cambio["nombre"],
        "|",
        cambio["anterior"],
        "->",
        cambio["nueva"]
    )

sin_cambios = len(cursos) - len(cambios) - len(sin_clasificar)

print("\n========== RESUMEN ==========")
print("Cursos analizados:", len(cursos))
print("Cursos que necesitan correccion:", len(cambios))
print("Cursos sin cambios:", sin_cambios)
print("Cursos sin clasificar:", len(sin_clasificar))

if sin_clasificar:
    print("\n========== REVISAR MANUALMENTE ==========")

    for curso in sin_clasificar:
        print(
            curso["curso_id"],
            "|",
            curso["nombre"],
            "| Categoria actual:",
            curso["categoria_actual"]
        )


# ==========================================
# VALIDAR SIMULACION
# ==========================================

if "--confirmar" not in sys.argv:
    print("\nSIMULACION TERMINADA.")
    print("No se modifico la base de datos.")
    print(
        "\nPara aplicar los cambios ejecuta:"
        "\npython scripts\\corregir_categorias.py --confirmar"
    )
    sys.exit(0)


# No permitir cambios si hay cursos sin clasificar.
if sin_clasificar:
    print("\nERROR: Hay cursos sin clasificar.")
    print("Corrige las reglas antes de confirmar.")
    sys.exit(1)


# ==========================================
# CREAR RESPALDO
# ==========================================

carpeta_respaldos = os.path.join(
    RUTA_PROYECTO,
    "respaldos"
)

os.makedirs(carpeta_respaldos, exist_ok=True)

fecha = datetime.now().strftime("%Y%m%d_%H%M%S")

ruta_respaldo = os.path.join(
    carpeta_respaldos,
    f"cursos_antes_correccion_{fecha}.json"
)

cursos_completos = list(coleccion.find({}))

with open(ruta_respaldo, "w", encoding="utf-8") as archivo:
    archivo.write(
        dumps(
            cursos_completos,
            ensure_ascii=False,
            indent=2
        )
    )

print("\nRespaldo creado:", ruta_respaldo)


# ==========================================
# ACTUALIZAR CATEGORIAS
# ==========================================

actualizados = 0

for cambio in cambios:
    resultado = coleccion.update_one(
        {"curso_id": cambio["curso_id"]},
        {
            "$set": {
                "categoria": cambio["nueva"]
            }
        }
    )

    if resultado.modified_count:
        actualizados += 1


# ==========================================
# RESULTADO FINAL
# ==========================================

print("\n========== PROCESO TERMINADO ==========")
print("Categorias actualizadas:", actualizados)
print("Total de cursos:", coleccion.count_documents({}))

print("\nCategorias finales:")

for dato in coleccion.aggregate([
    {
        "$group": {
            "_id": "$categoria",
            "total": {"$sum": 1}
        }
    },
    {"$sort": {"_id": 1}}
]):
    print(dato["_id"], "->", dato["total"])

print("\nEmpleados sin modificar.")
print("Capacitaciones sin modificar.")
print("Evaluaciones sin modificar.")
