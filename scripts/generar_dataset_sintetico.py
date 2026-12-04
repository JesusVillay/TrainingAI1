
import csv
import math
import random
from pathlib import Path


# ==========================================
# CONFIGURACION GENERAL
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]

CARPETA_SALIDA = BASE_DIR / "datos_sinteticos"

ARCHIVO_SALIDA = (
    CARPETA_SALIDA / "dataset_capacitacion.csv"
)

TOTAL_REGISTROS = 20000

SEMILLA = 42

random.seed(SEMILLA)


# ==========================================
# FUNCIONES AUXILIARES
# ==========================================

def calcular_probabilidad_riesgo(
    cumplimiento,
    dias_vencimiento,
    reprogramaciones,
    asistencia,
    promedio,
    cursos_pendientes
):
    """
    Calcula una probabilidad sintética de incumplimiento.

    No representa una predicción real.
    Se utiliza para generar etiquetas de entrenamiento.
    """

    puntuacion = -2.2

    puntuacion += (100 - cumplimiento) * 0.035

    if cursos_pendientes > 0:
        puntuacion += max(
            0,
            14 - dias_vencimiento
        ) * 0.055
    else:
        puntuacion -= 0.5

    puntuacion += reprogramaciones * 0.42

    puntuacion += max(
        0,
        80 - asistencia
    ) * 0.035

    puntuacion += max(
        0,
        75 - promedio
    ) * 0.025

    if cursos_pendientes >= 5:
        puntuacion += 0.35

    # Funcion sigmoide para obtener un valor entre 0 y 1.
    probabilidad = 1 / (1 + math.exp(-puntuacion))

    return probabilidad


# ==========================================
# GENERACION DEL DATASET
# ==========================================

def generar_dataset():

    CARPETA_SALIDA.mkdir(
        parents=True,
        exist_ok=True
    )

    registros = []

    riesgos_altos = 0
    riesgos_bajos = 0

    for numero in range(1, TOTAL_REGISTROS + 1):

        # Identificador ficticio.
        empleado_id = f"EMP-SIM-{numero:05d}"

        # Antiguedad del empleado.
        antiguedad_dias = random.randint(
            30,
            5000
        )

        # Cursos asignados y completados.
        cursos_asignados = random.randint(
            3,
            15
        )

        cursos_completados = random.randint(
            0,
            cursos_asignados
        )

        cursos_pendientes = (
            cursos_asignados - cursos_completados
        )

        # Porcentaje de cumplimiento.
        porcentaje_cumplimiento = round(
            (
                cursos_completados
                / cursos_asignados
            ) * 100,
            2
        )

        # Dias para el siguiente vencimiento.
        if cursos_pendientes > 0:
            dias_para_vencimiento = random.randint(
                -30,
                60
            )
        else:
            dias_para_vencimiento = 999

        # Reprogramaciones.
        reprogramaciones = random.randint(
            0,
            4
        )

        # Horas acumuladas de capacitacion.
        horas_capacitacion = round(
            cursos_completados
            * random.uniform(1.5, 8.0),
            2
        )

        # Porcentaje de asistencia.
        asistencia_porcentaje = round(
            random.uniform(50, 100),
            2
        )

        # Promedio de evaluaciones.
        promedio_evaluaciones = round(
            random.uniform(50, 100),
            2
        )

        # Calcular probabilidad sintetica.
        probabilidad_riesgo = calcular_probabilidad_riesgo(
            porcentaje_cumplimiento,
            dias_para_vencimiento,
            reprogramaciones,
            asistencia_porcentaje,
            promedio_evaluaciones,
            cursos_pendientes
        )

        # Generar variable objetivo con variacion aleatoria.
        riesgo_incumplimiento = (
            1
            if random.random() < probabilidad_riesgo
            else 0
        )

        if riesgo_incumplimiento == 1:
            riesgos_altos += 1
        else:
            riesgos_bajos += 1

        # Construir registro.
        registro = {
            "empleado_id": empleado_id,
            "antiguedad_dias": antiguedad_dias,
            "cursos_asignados": cursos_asignados,
            "cursos_completados": cursos_completados,
            "cursos_pendientes": cursos_pendientes,
            "porcentaje_cumplimiento": porcentaje_cumplimiento,
            "dias_para_vencimiento": dias_para_vencimiento,
            "reprogramaciones": reprogramaciones,
            "horas_capacitacion": horas_capacitacion,
            "asistencia_porcentaje": asistencia_porcentaje,
            "promedio_evaluaciones": promedio_evaluaciones,
            "riesgo_incumplimiento": riesgo_incumplimiento,
        }

        registros.append(registro)

    # ======================================
    # EXPORTAR ARCHIVO CSV
    # ======================================

    campos = [
        "empleado_id",
        "antiguedad_dias",
        "cursos_asignados",
        "cursos_completados",
        "cursos_pendientes",
        "porcentaje_cumplimiento",
        "dias_para_vencimiento",
        "reprogramaciones",
        "horas_capacitacion",
        "asistencia_porcentaje",
        "promedio_evaluaciones",
        "riesgo_incumplimiento",
    ]

    with ARCHIVO_SALIDA.open(
        "w",
        newline="",
        encoding="utf-8-sig"
    ) as archivo:

        escritor = csv.DictWriter(
            archivo,
            fieldnames=campos
        )

        escritor.writeheader()
        escritor.writerows(registros)

    # ======================================
    # MOSTRAR RESULTADOS
    # ======================================

    print("\n======================================")
    print(" GENERACION DEL DATASET TRAININGAI")
    print("======================================")

    print("\nRESUMEN GENERAL")
    print("--------------------------------------")

    print("Total de registros:", TOTAL_REGISTROS)

    print("Variables:", len(campos))

    print("Riesgo bajo:", riesgos_bajos)

    print("Riesgo alto:", riesgos_altos)

    print(
        "Porcentaje de riesgo alto:",
        round(
            (riesgos_altos / TOTAL_REGISTROS) * 100,
            2
        ),
        "%"
    )

    print("\nPRIMEROS CINCO REGISTROS")
    print("--------------------------------------")

    for registro in registros[:5]:
        print(registro)

    print("\nARCHIVO GENERADO")
    print("--------------------------------------")

    print(ARCHIVO_SALIDA)

    print("\nDataset generado correctamente.")


# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

if __name__ == "__main__":
    generar_dataset()
