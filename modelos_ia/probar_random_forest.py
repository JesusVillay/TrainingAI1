
from pathlib import Path
import joblib


# Rutas del proyecto
BASE_DIR = Path(__file__).resolve().parents[1]

ARCHIVO_MODELO = (
    BASE_DIR
    / "modelos_ia"
    / "entrenados"
    / "random_forest_capacitacion.joblib"
)


def probar_prediccion():

    print("\n======================================")
    print(" PRUEBA DE PREDICCION TRAININGAI")
    print("======================================")

    # Cargar modelo
    if not ARCHIVO_MODELO.exists():
        raise FileNotFoundError(
            "No se encontro el modelo entrenado."
        )

    datos = joblib.load(ARCHIVO_MODELO)

    modelo = datos["modelo"]
    variables = datos["variables"]

    # Empleado ficticio
    empleado = {
        "antiguedad_dias": 942,
        "cursos_asignados": 3,
        "cursos_completados": 2,
        "cursos_pendientes": 1,
        "porcentaje_cumplimiento": 66.67,
        "dias_para_vencimiento": 1,
        "reprogramaciones": 1,
        "horas_capacitacion": 4.81,
        "asistencia_porcentaje": 55.12,
        "promedio_evaluaciones": 87.03
    }

    # Preparar datos
    entrada = [[
        empleado[variable]
        for variable in variables
    ]]

    # Obtener prediccion y probabilidades
    prediccion = modelo.predict(entrada)[0]

    probabilidades = modelo.predict_proba(entrada)[0]

    print("\nEMPLEADO ANALIZADO")
    print("--------------------------------------")

    for variable, valor in empleado.items():
        print(f"{variable}: {valor}")

    print("\nRESULTADO")
    print("--------------------------------------")

    if prediccion == 1:
        print("RIESGO DE INCUMPLIMIENTO: ALTO")
    else:
        print("RIESGO DE INCUMPLIMIENTO: BAJO")

    print("\nPROBABILIDADES DEL MODELO")
    print("--------------------------------------")
    print(
        f"Riesgo bajo: {probabilidades[0] * 100:.2f}%"
    )
    print(
        f"Riesgo alto: {probabilidades[1] * 100:.2f}%"
    )

    print("\nPrueba finalizada correctamente.")


if __name__ == "__main__":
    probar_prediccion()
