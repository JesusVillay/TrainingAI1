
import json
from pathlib import Path

import joblib
import pandas as pd
import tensorflow as tf

from django.conf import settings


BASE_DIR = Path(settings.BASE_DIR)

RUTA_DATASET = BASE_DIR / "datos_sinteticos" / "dataset_capacitacion.csv"
RUTA_MODELO = BASE_DIR / "modelos_ia" / "entrenados" / "cnn_capacitacion.keras"
RUTA_ESCALADOR = BASE_DIR / "modelos_ia" / "entrenados" / "escalador_cnn.joblib"
RUTA_METRICAS = BASE_DIR / "modelos_ia" / "entrenados" / "metricas_cnn.json"
RUTA_CONFIGURACION = BASE_DIR / "modelos_ia" / "entrenados" / "configuracion_cnn.json"


def convertir_porcentaje(valor):
    try:
        return round(float(valor) * 100, 2)
    except (TypeError, ValueError):
        return 0.0


def normalizar_riesgo(valor):
    if pd.isna(valor):
        return "No disponible"

    texto = str(valor).strip().lower()

    if texto in ("1", "1.0", "alto", "riesgo alto"):
        return "Riesgo alto"

    if texto in ("0", "0.0", "bajo", "riesgo bajo"):
        return "Riesgo bajo"

    return str(valor)


def cargar_analisis_cnn():
    archivos = [
        RUTA_DATASET,
        RUTA_MODELO,
        RUTA_ESCALADOR,
        RUTA_METRICAS,
        RUTA_CONFIGURACION,
    ]

    faltantes = [str(ruta) for ruta in archivos if not ruta.exists()]

    if faltantes:
        raise FileNotFoundError(
            "No se encontraron los siguientes archivos: "
            + ", ".join(faltantes)
        )

    with open(RUTA_METRICAS, "r", encoding="utf-8") as archivo:
        metricas = json.load(archivo)

    with open(RUTA_CONFIGURACION, "r", encoding="utf-8") as archivo:
        configuracion = json.load(archivo)

    variables = configuracion.get("columnas_caracteristicas", [])
    objetivo = configuracion.get("columna_objetivo", "riesgo_incumplimiento")
    umbral = float(configuracion.get("umbral_clasificacion", 0.5))

    if not variables:
        raise ValueError("La configuración CNN no contiene variables de entrada.")

    datos = pd.read_csv(RUTA_DATASET)

    columnas_requeridas = variables + [objetivo]
    faltantes_columnas = [
        columna for columna in columnas_requeridas
        if columna not in datos.columns
    ]

    if faltantes_columnas:
        raise ValueError(
            "Faltan columnas en el dataset: "
            + ", ".join(faltantes_columnas)
        )

    datos = datos.dropna(subset=columnas_requeridas).copy()

    if datos.empty:
        raise ValueError("No existen registros completos para realizar predicciones.")

    escalador = joblib.load(RUTA_ESCALADOR)
    modelo = tf.keras.models.load_model(
        RUTA_MODELO,
        compile=False
    )

    # Se utiliza el mismo orden de variables definido durante el entrenamiento.
    muestra = datos[variables].head(10).copy()

    valores_escalados = escalador.transform(muestra)
    valores_cnn = valores_escalados.reshape(
        valores_escalados.shape[0],
        len(variables),
        1
    )

    probabilidades = modelo.predict(
        valores_cnn,
        verbose=0
    ).reshape(-1)

    predicciones = []

    for indice, probabilidad in enumerate(probabilidades):
        registro = datos.iloc[indice]

        riesgo_real = normalizar_riesgo(registro[objetivo])
        riesgo_predicho = (
            "Riesgo alto"
            if float(probabilidad) >= umbral
            else "Riesgo bajo"
        )

        predicciones.append({
            "empleado_id": str(registro.get("empleado_id", "No disponible")),
            "riesgo_real": riesgo_real,
            "riesgo_predicho": riesgo_predicho,
            "probabilidad_alta": convertir_porcentaje(probabilidad),
            "coincide": riesgo_real == riesgo_predicho,
            "cumplimiento": round(
                float(registro.get("porcentaje_cumplimiento", 0) or 0),
                2
            ),
        })

    matriz = metricas.get("matriz_confusion", [[0, 0], [0, 0]])

    contexto = {
        "error_cnn": "",

        "cnn_exactitud": convertir_porcentaje(metricas.get("accuracy")),
        "cnn_precision": convertir_porcentaje(metricas.get("precision")),
        "cnn_sensibilidad": convertir_porcentaje(metricas.get("recall")),
        "cnn_f1": convertir_porcentaje(metricas.get("f1_score")),
        "cnn_auc_roc": convertir_porcentaje(metricas.get("auc_roc")),
        "cnn_auc_pr": convertir_porcentaje(
            metricas.get("auc_precision_recall")
        ),

        "cnn_entrenamiento": metricas.get("registros_entrenamiento", 0),
        "cnn_validacion": metricas.get("registros_validacion", 0),
        "cnn_prueba": metricas.get("registros_prueba", 0),
        "cnn_epocas": metricas.get("epocas_ejecutadas", 0),
        "cnn_registros_totales": metricas.get("registros_totales", 0),

        "cnn_matriz_00": matriz[0][0],
        "cnn_matriz_01": matriz[0][1],
        "cnn_matriz_10": matriz[1][0],
        "cnn_matriz_11": matriz[1][1],

        "cnn_umbral": round(umbral * 100, 1),
        "cnn_predicciones": predicciones,
        "cnn_variables": variables,
    }

    return contexto
