
import json
import random
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import tensorflow as tf

from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_class_weight
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report,
    roc_auc_score,
    average_precision_score,
)

# ============================================================
# CONFIGURACIÓN
# ============================================================

SEMILLA = 42

random.seed(SEMILLA)
np.random.seed(SEMILLA)
tf.keras.utils.set_random_seed(SEMILLA)

BASE_DIR = Path(__file__).resolve().parent.parent

RUTA_DATASET = BASE_DIR / "datos_sinteticos" / "dataset_capacitacion.csv"

CARPETA_SALIDA = BASE_DIR / "modelos_ia" / "entrenados"
CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)

RUTA_MODELO_TEMPORAL = CARPETA_SALIDA / "deep_learning_mejor.keras"
RUTA_MODELO = CARPETA_SALIDA / "deep_learning_capacitacion.keras"
RUTA_ESCALADOR = CARPETA_SALIDA / "escalador_deep_learning.joblib"
RUTA_METRICAS = CARPETA_SALIDA / "metricas_deep_learning.json"
RUTA_HISTORIAL = CARPETA_SALIDA / "historial_deep_learning.csv"
RUTA_CONFIGURACION = CARPETA_SALIDA / "configuracion_deep_learning.json"

COLUMNAS_CARACTERISTICAS = [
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
]

COLUMNA_OBJETIVO = "riesgo_incumplimiento"


# ============================================================
# CARGA Y VALIDACIÓN DE DATOS
# ============================================================

def cargar_datos():
    if not RUTA_DATASET.exists():
        raise FileNotFoundError(
            f"No se encontró el conjunto de datos: {RUTA_DATASET}"
        )

    df = pd.read_csv(RUTA_DATASET)

    columnas_necesarias = (
        COLUMNAS_CARACTERISTICAS + [COLUMNA_OBJETIVO]
    )

    faltantes = [
        columna
        for columna in columnas_necesarias
        if columna not in df.columns
    ]

    if faltantes:
        raise ValueError(
            f"Faltan columnas necesarias: {faltantes}"
        )

    if df[columnas_necesarias].isnull().any().any():
        raise ValueError(
            "Existen valores faltantes en las variables del modelo."
        )

    X = df[COLUMNAS_CARACTERISTICAS].copy()
    y = df[COLUMNA_OBJETIVO].copy()

    if set(y.unique()) != {0, 1}:
        raise ValueError(
            "La variable de riesgo debe contener las clases 0 y 1."
        )

    if not all(
        pd.api.types.is_numeric_dtype(X[columna])
        for columna in COLUMNAS_CARACTERISTICAS
    ):
        raise ValueError(
            "Todas las características deben ser numéricas."
        )

    return X, y.astype(int), df


# ============================================================
# CONSTRUCCIÓN DE LA RED NEURONAL
# ============================================================

def construir_modelo(numero_caracteristicas):
    modelo = tf.keras.Sequential([
        tf.keras.layers.Input(
            shape=(numero_caracteristicas,)
        ),

        tf.keras.layers.Dense(
            64,
            activation="relu"
        ),

        tf.keras.layers.BatchNormalization(),

        tf.keras.layers.Dropout(0.25),

        tf.keras.layers.Dense(
            32,
            activation="relu"
        ),

        tf.keras.layers.Dropout(0.20),

        tf.keras.layers.Dense(
            16,
            activation="relu"
        ),

        tf.keras.layers.Dense(
            1,
            activation="sigmoid"
        ),
    ])

    modelo.compile(
        optimizer=tf.keras.optimizers.Adam(
            learning_rate=0.001
        ),

        loss="binary_crossentropy",

        metrics=[
            "accuracy",
            tf.keras.metrics.Precision(name="precision"),
            tf.keras.metrics.Recall(name="recall"),
            tf.keras.metrics.AUC(name="auc"),
        ],
    )

    return modelo


# ============================================================
# ENTRENAMIENTO Y EVALUACIÓN
# ============================================================

def entrenar():
    print("\n" + "=" * 60)
    print("ENTRENAMIENTO DE DEEP LEARNING")
    print("=" * 60)

    print("\n1. Cargando conjunto de datos...")

    X, y, df = cargar_datos()

    print(f"Registros disponibles: {len(X)}")
    print(f"Características: {len(COLUMNAS_CARACTERISTICAS)}")

    print("\nDistribución de clases:")
    print(y.value_counts().sort_index())

    # --------------------------------------------------------
    # División de entrenamiento y prueba
    # --------------------------------------------------------

    X_entrenamiento, X_prueba, y_entrenamiento, y_prueba = (
        train_test_split(
            X,
            y,
            test_size=0.20,
            random_state=SEMILLA,
            stratify=y,
        )
    )

    print("\n2. Preparando los datos...")

    escalador = StandardScaler()

    X_entrenamiento_escalado = escalador.fit_transform(
        X_entrenamiento
    )

    X_prueba_escalado = escalador.transform(
        X_prueba
    )

    # --------------------------------------------------------
    # Pesos para equilibrar las clases
    # --------------------------------------------------------

    clases = np.array([0, 1])

    pesos = compute_class_weight(
        class_weight="balanced",
        classes=clases,
        y=y_entrenamiento.to_numpy(),
    )

    pesos_clases = {
        int(clase): float(peso)
        for clase, peso in zip(clases, pesos)
    }

    print("\nPesos de las clases:")
    print(pesos_clases)

    # --------------------------------------------------------
    # Construcción del modelo
    # --------------------------------------------------------

    print("\n3. Construyendo la red neuronal...")

    modelo = construir_modelo(
        numero_caracteristicas=X_entrenamiento.shape[1]
    )

    modelo.summary()

    # --------------------------------------------------------
    # Configuración de entrenamiento
    # --------------------------------------------------------

    callbacks = [
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=12,
            restore_best_weights=True,
            verbose=1,
        ),

        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.5,
            patience=5,
            min_lr=0.00001,
            verbose=1,
        ),

        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(RUTA_MODELO_TEMPORAL),
            monitor="val_loss",
            save_best_only=True,
            verbose=1,
        ),
    ]

    print("\n4. Iniciando entrenamiento...")

    historial = modelo.fit(
        X_entrenamiento_escalado,
        y_entrenamiento.to_numpy(),

        epochs=100,

        batch_size=64,

        validation_split=0.20,

        class_weight=pesos_clases,

        callbacks=callbacks,

        shuffle=True,

        verbose=1,
    )

    # --------------------------------------------------------
    # Recuperar el mejor modelo
    # --------------------------------------------------------

    print("\n5. Recuperando el mejor modelo...")

    mejor_modelo = tf.keras.models.load_model(
        RUTA_MODELO_TEMPORAL
    )

    mejor_modelo.save(RUTA_MODELO)

    # --------------------------------------------------------
    # Evaluación con datos que no participaron
    # en el entrenamiento
    # --------------------------------------------------------

    print("\n6. Evaluando el modelo...")

    probabilidades = mejor_modelo.predict(
        X_prueba_escalado,
        verbose=0,
    ).ravel()

    predicciones = (
        probabilidades >= 0.5
    ).astype(int)

    y_real = y_prueba.to_numpy()

    accuracy = accuracy_score(
        y_real,
        predicciones
    )

    precision = precision_score(
        y_real,
        predicciones,
        zero_division=0
    )

    recall = recall_score(
        y_real,
        predicciones,
        zero_division=0
    )

    f1 = f1_score(
        y_real,
        predicciones,
        zero_division=0
    )

    matriz = confusion_matrix(
        y_real,
        predicciones,
        labels=[0, 1]
    )

    reporte = classification_report(
        y_real,
        predicciones,
        labels=[0, 1],
        target_names=["Riesgo bajo", "Riesgo alto"],
        output_dict=True,
        zero_division=0,
    )

    auc_roc = roc_auc_score(
        y_real,
        probabilidades
    )

    auc_pr = average_precision_score(
        y_real,
        probabilidades
    )

    # --------------------------------------------------------
    # Guardar archivos
    # --------------------------------------------------------

    joblib.dump(
        escalador,
        RUTA_ESCALADOR
    )

    pd.DataFrame(historial.history).to_csv(
        RUTA_HISTORIAL,
        index=False,
    )

    configuracion = {
        "columnas_caracteristicas": COLUMNAS_CARACTERISTICAS,
        "columna_objetivo": COLUMNA_OBJETIVO,
        "umbral_clasificacion": 0.5,
        "clases": {
            "0": "Riesgo bajo",
            "1": "Riesgo alto",
        },
        "semilla": SEMILLA,
    }

    with open(
        RUTA_CONFIGURACION,
        "w",
        encoding="utf-8"
    ) as archivo:
        json.dump(
            configuracion,
            archivo,
            ensure_ascii=False,
            indent=4,
        )

    metricas = {
        "modelo": "Deep Learning",
        "tensorflow": tf.__version__,
        "registros_totales": int(len(df)),
        "registros_entrenamiento": int(len(X_entrenamiento)),
        "registros_prueba": int(len(X_prueba)),
        "caracteristicas": COLUMNAS_CARACTERISTICAS,
        "epocas_ejecutadas": len(historial.history["loss"]),
        "accuracy": float(accuracy),
        "precision": float(precision),
        "recall": float(recall),
        "f1_score": float(f1),
        "auc_roc": float(auc_roc),
        "auc_precision_recall": float(auc_pr),
        "matriz_confusion": matriz.tolist(),
        "reporte_clasificacion": reporte,
        "distribucion_original": {
            str(clase): int(cantidad)
            for clase, cantidad in y.value_counts().items()
        },
    }

    with open(
        RUTA_METRICAS,
        "w",
        encoding="utf-8"
    ) as archivo:
        json.dump(
            metricas,
            archivo,
            ensure_ascii=False,
            indent=4,
        )

    if RUTA_MODELO_TEMPORAL.exists():
        RUTA_MODELO_TEMPORAL.unlink()

    # --------------------------------------------------------
    # Resultados
    # --------------------------------------------------------

    print("\n" + "=" * 60)
    print("RESULTADOS DEL ENTRENAMIENTO")
    print("=" * 60)

    print(f"Accuracy:  {accuracy:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1-score:  {f1:.4f}")
    print(f"AUC-ROC:   {auc_roc:.4f}")
    print(f"AUC-PR:    {auc_pr:.4f}")

    print("\nMatriz de confusión:")
    print(matriz)

    print("\nReporte de clasificación:")
    print(
        classification_report(
            y_real,
            predicciones,
            labels=[0, 1],
            target_names=["Riesgo bajo", "Riesgo alto"],
            zero_division=0,
        )
    )

    print("\nArchivos generados:")
    print(f"Modelo:      {RUTA_MODELO}")
    print(f"Escalador:   {RUTA_ESCALADOR}")
    print(f"Métricas:    {RUTA_METRICAS}")
    print(f"Historial:   {RUTA_HISTORIAL}")
    print(f"Configuración: {RUTA_CONFIGURACION}")

    print("\nEntrenamiento finalizado correctamente.")


if __name__ == "__main__":
    try:
        entrenar()

    except Exception as error:
        print("\nERROR DURANTE EL ENTRENAMIENTO:")
        print(error)
        raise
