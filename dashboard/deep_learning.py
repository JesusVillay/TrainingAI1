
import json
from pathlib import Path

import joblib
import pandas as pd

from django.conf import settings


BASE_DIR = Path(settings.BASE_DIR)
RUTA_ENTRENADOS = BASE_DIR / "modelos_ia" / "entrenados"

RUTA_DATASET_DL = (
    BASE_DIR / "datos_sinteticos" / "dataset_capacitacion.csv"
)

RUTA_MODELO_DL = (
    RUTA_ENTRENADOS / "deep_learning_capacitacion.keras"
)

RUTA_ESCALADOR_DL = (
    RUTA_ENTRENADOS / "escalador_deep_learning.joblib"
)

RUTA_METRICAS_DL = (
    RUTA_ENTRENADOS / "metricas_deep_learning.json"
)

RUTA_CONFIGURACION_DL = (
    RUTA_ENTRENADOS / "configuracion_deep_learning.json"
)


def cargar_analisis_deep_learning():
    """
    Carga el modelo neuronal entrenado, el escalador,
    las métricas de evaluación y una muestra de predicciones.

    No realiza un nuevo entrenamiento.
    """

    archivos = [
        RUTA_DATASET_DL,
        RUTA_MODELO_DL,
        RUTA_ESCALADOR_DL,
        RUTA_METRICAS_DL,
        RUTA_CONFIGURACION_DL,
    ]

    for archivo in archivos:
        if not archivo.exists():
            raise FileNotFoundError(
                f"No se encontró el archivo requerido: {archivo}"
            )

    # ---------------------------------------------
    # CARGAR MÉTRICAS Y CONFIGURACIÓN
    # ---------------------------------------------

    with open(RUTA_METRICAS_DL, "r", encoding="utf-8") as archivo:
        metricas = json.load(archivo)

    with open(
        RUTA_CONFIGURACION_DL,
        "r",
        encoding="utf-8"
    ) as archivo:
        configuracion = json.load(archivo)

    variables = configuracion.get(
        "columnas_caracteristicas",
        []
    )

    if not variables:
        raise ValueError(
            "No se encontraron las variables del modelo."
        )

    # Verificar que se utilicen las mismas variables
    # y el mismo orden que durante el entrenamiento.
    if variables != metricas.get("caracteristicas"):
        raise ValueError(
            "Las variables de la configuración no coinciden "
            "con las registradas en las métricas."
        )

    # ---------------------------------------------
    # CARGAR DATASET
    # ---------------------------------------------

    dataset = pd.read_csv(RUTA_DATASET_DL)

    columnas_requeridas = variables + [
        "empleado_id",
        "riesgo_incumplimiento",
    ]

    faltantes = [
        columna
        for columna in columnas_requeridas
        if columna not in dataset.columns
    ]

    if faltantes:
        raise ValueError(
            "Faltan columnas en el dataset: "
            + ", ".join(faltantes)
        )

    if dataset.empty:
        raise ValueError("El dataset está vacío.")

    # Validar y convertir las variables de entrada.
    datos = dataset[variables].copy()

    for columna in variables:
        datos[columna] = pd.to_numeric(
            datos[columna],
            errors="raise"
        )

    if datos.isnull().any().any():
        raise ValueError(
            "El dataset contiene valores vacíos en las variables "
            "necesarias para realizar las predicciones."
        )

    # ---------------------------------------------
    # CARGAR ESCALADOR Y MODELO
    # ---------------------------------------------

    escalador = joblib.load(RUTA_ESCALADOR_DL)

    # La importación se realiza aquí para evitar cargar
    # TensorFlow cuando no se necesita este análisis.
    import tensorflow as tf

    modelo = tf.keras.models.load_model(
        RUTA_MODELO_DL,
        compile=False
    )

    # ---------------------------------------------
    # GENERAR UNA MUESTRA DE PREDICCIONES
    # ---------------------------------------------

    cantidad_muestra = min(10, len(dataset))

    ejemplos = dataset.head(cantidad_muestra).copy()

    datos_ejemplo = ejemplos[variables].copy()

    for columna in variables:
        datos_ejemplo[columna] = pd.to_numeric(
            datos_ejemplo[columna],
            errors="raise"
        )

    datos_escalados = escalador.transform(datos_ejemplo)

    probabilidades = modelo.predict(
        datos_escalados,
        verbose=0
    ).reshape(-1)

    umbral = float(
        configuracion.get("umbral_clasificacion", 0.5)
    )

    resultados = []

    for indice, (_, registro) in enumerate(
        ejemplos.iterrows()
    ):
        probabilidad_alto = float(probabilidades[indice])

        riesgo_predicho = int(
            probabilidad_alto >= umbral
        )

        riesgo_real = int(
            registro["riesgo_incumplimiento"]
        )

        resultados.append({
            "empleado_id": str(registro["empleado_id"]),

            "cursos_asignados": int(
                registro["cursos_asignados"]
            ),

            "cursos_pendientes": int(
                registro["cursos_pendientes"]
            ),

            "cumplimiento": round(
                float(registro["porcentaje_cumplimiento"]),
                2
            ),

            "riesgo_real": riesgo_real,

            "riesgo_predicho": riesgo_predicho,

            "probabilidad_alto": round(
                probabilidad_alto * 100,
                2
            ),

            "probabilidad_bajo": round(
                (1 - probabilidad_alto) * 100,
                2
            ),
        })

    # ---------------------------------------------
    # PREPARAR PORCENTAJES PARA LA PLANTILLA
    # ---------------------------------------------

    def porcentaje_metrica(nombre):
        return round(
            float(metricas.get(nombre, 0)) * 100,
            2
        )

    metricas_presentacion = {
        "accuracy": porcentaje_metrica("accuracy"),
        "precision": porcentaje_metrica("precision"),
        "recall": porcentaje_metrica("recall"),
        "f1_score": porcentaje_metrica("f1_score"),
        "auc_roc": porcentaje_metrica("auc_roc"),
        "auc_precision_recall": porcentaje_metrica(
            "auc_precision_recall"
        ),
        "matriz_confusion": metricas.get(
            "matriz_confusion",
            [[0, 0], [0, 0]]
        ),
    }

    return {
        "metricas_deep_learning": metricas_presentacion,

        "resultados_deep_learning": resultados,

        "total_registros_deep_learning": metricas.get(
            "registros_totales",
            len(dataset)
        ),

        "total_entrenamiento_deep_learning": metricas.get(
            "registros_entrenamiento",
            0
        ),

        "total_prueba_deep_learning": metricas.get(
            "registros_prueba",
            0
        ),

        "epocas_deep_learning": metricas.get(
            "epocas_ejecutadas",
            0
        ),

        "umbral_deep_learning": round(
            umbral * 100,
            2
        ),
    }
