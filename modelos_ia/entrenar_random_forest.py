
import csv
import json
from pathlib import Path

import joblib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score
)


# ==========================================
# CONFIGURACION
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[1]

ARCHIVO_DATASET = (
    BASE_DIR
    / "datos_sinteticos"
    / "dataset_capacitacion.csv"
)

CARPETA_MODELOS = (
    BASE_DIR
    / "modelos_ia"
    / "entrenados"
)

ARCHIVO_MODELO = (
    CARPETA_MODELOS
    / "random_forest_capacitacion.joblib"
)

ARCHIVO_METRICAS = (
    CARPETA_MODELOS
    / "metricas_random_forest.json"
)

VARIABLE_OBJETIVO = "riesgo_incumplimiento"

VARIABLES_ENTRADA = [
    "antiguedad_dias",
    "cursos_asignados",
    "cursos_completados",
    "cursos_pendientes",
    "porcentaje_cumplimiento",
    "dias_para_vencimiento",
    "reprogramaciones",
    "horas_capacitacion",
    "asistencia_porcentaje",
    "promedio_evaluaciones"
]


# ==========================================
# CARGAR DATASET
# ==========================================

def cargar_dataset():

    if not ARCHIVO_DATASET.exists():
        raise FileNotFoundError(
            f"No se encontro el dataset: {ARCHIVO_DATASET}"
        )

    with ARCHIVO_DATASET.open(
        "r",
        encoding="utf-8-sig",
        newline=""
    ) as archivo:

        lector = csv.DictReader(archivo)
        registros = list(lector)

    if not registros:
        raise ValueError("El dataset esta vacio.")

    X = []
    y = []

    for registro in registros:

        caracteristicas = [
            float(registro[columna])
            for columna in VARIABLES_ENTRADA
        ]

        etiqueta = int(
            registro[VARIABLE_OBJETIVO]
        )

        X.append(caracteristicas)
        y.append(etiqueta)

    return X, y


# ==========================================
# ENTRENAR MODELO
# ==========================================

def entrenar_modelo():

    print("\n======================================")
    print(" ENTRENAMIENTO RANDOM FOREST")
    print("======================================")

    CARPETA_MODELOS.mkdir(
        parents=True,
        exist_ok=True
    )

    X, y = cargar_dataset()

    print("\nDATOS CARGADOS")
    print("--------------------------------------")
    print("Total de registros:", len(X))
    print("Variables de entrada:", len(VARIABLES_ENTRADA))
    print("Registros de riesgo bajo:", y.count(0))
    print("Registros de riesgo alto:", y.count(1))

    # Separar entrenamiento y prueba.
    X_entrenamiento, X_prueba, y_entrenamiento, y_prueba = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=42,
            stratify=y
        )
    )

    print("\nDIVISION DE DATOS")
    print("--------------------------------------")
    print("Datos de entrenamiento:", len(X_entrenamiento))
    print("Datos de prueba:", len(X_prueba))

    # Crear clasificador.
    modelo = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_split=5,
        min_samples_leaf=2,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    )

    print("\nEntrenando modelo...")

    modelo.fit(
        X_entrenamiento,
        y_entrenamiento
    )

    # Realizar predicciones.
    predicciones = modelo.predict(X_prueba)

    # Calcular metricas.
    metricas = {
        "total_registros": len(X),
        "registros_entrenamiento": len(X_entrenamiento),
        "registros_prueba": len(X_prueba),
        "variables_utilizadas": VARIABLES_ENTRADA,
        "accuracy": round(
            accuracy_score(y_prueba, predicciones),
            4
        ),
        "precision": round(
            precision_score(
                y_prueba,
                predicciones,
                zero_division=0
            ),
            4
        ),
        "recall": round(
            recall_score(
                y_prueba,
                predicciones,
                zero_division=0
            ),
            4
        ),
        "f1_score": round(
            f1_score(
                y_prueba,
                predicciones,
                zero_division=0
            ),
            4
        ),
        "matriz_confusion": confusion_matrix(
            y_prueba,
            predicciones
        ).tolist(),
        "reporte_clasificacion": classification_report(
            y_prueba,
            predicciones,
            output_dict=True,
            zero_division=0
        )
    }

    # Guardar modelo.
    joblib.dump(
        {
            "modelo": modelo,
            "variables": VARIABLES_ENTRADA
        },
        ARCHIVO_MODELO
    )

    # Guardar metricas.
    with ARCHIVO_METRICAS.open(
        "w",
        encoding="utf-8"
    ) as archivo:

        json.dump(
            metricas,
            archivo,
            indent=4,
            ensure_ascii=False
        )

    # Mostrar resultados.
    print("\nRESULTADOS DEL MODELO")
    print("--------------------------------------")
    print("Exactitud:", metricas["accuracy"])
    print("Precision:", metricas["precision"])
    print("Recall:", metricas["recall"])
    print("F1-score:", metricas["f1_score"])

    print("\nMATRIZ DE CONFUSION")
    print("--------------------------------------")
    print(confusion_matrix(y_prueba, predicciones))

    print("\nREPORTE DE CLASIFICACION")
    print("--------------------------------------")
    print(
        classification_report(
            y_prueba,
            predicciones,
            zero_division=0
        )
    )

    print("\nARCHIVOS GENERADOS")
    print("--------------------------------------")
    print("Modelo:", ARCHIVO_MODELO)
    print("Metricas:", ARCHIVO_METRICAS)

    print("\nEntrenamiento finalizado correctamente.")


# ==========================================
# EJECUCION PRINCIPAL
# ==========================================

if __name__ == "__main__":
    entrenar_modelo()
