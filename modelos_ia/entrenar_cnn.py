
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
    roc_auc_score,
    average_precision_score,
    confusion_matrix,
    classification_report,
)


# =====================================================
# CONFIGURACIÓN GENERAL
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

RUTA_DATASET = (
    BASE_DIR
    / "datos_sinteticos"
    / "dataset_capacitacion.csv"
)

RUTA_SALIDA = (
    BASE_DIR
    / "modelos_ia"
    / "entrenados"
)

RUTA_SALIDA.mkdir(
    parents=True,
    exist_ok=True
)

SEMILLA = 42
UMBRAL = 0.5

random.seed(SEMILLA)
np.random.seed(SEMILLA)
tf.random.set_seed(SEMILLA)


# =====================================================
# VARIABLES DEL MODELO
# =====================================================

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


# =====================================================
# CARGA Y VALIDACIÓN DEL DATASET
# =====================================================

print("\n==============================================")
print(" ENTRENAMIENTO DEL MODELO CNN")
print("==============================================")

if not RUTA_DATASET.exists():
    raise FileNotFoundError(
        f"No se encontró el dataset: {RUTA_DATASET}"
    )

dataset = pd.read_csv(RUTA_DATASET)

columnas_requeridas = (
    COLUMNAS_CARACTERISTICAS
    + [COLUMNA_OBJETIVO]
)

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

dataset = dataset[columnas_requeridas].copy()

for columna in columnas_requeridas:
    dataset[columna] = pd.to_numeric(
        dataset[columna],
        errors="raise"
    )

if dataset.isnull().any().any():
    raise ValueError(
        "El dataset contiene valores nulos."
    )

X = dataset[COLUMNAS_CARACTERISTICAS].values.astype(
    np.float32
)

y = dataset[COLUMNA_OBJETIVO].values.astype(
    np.int32
)

clases = np.unique(y)

if not np.array_equal(clases, np.array([0, 1])):
    raise ValueError(
        "La variable objetivo debe contener las clases 0 y 1."
    )

print(f"Registros disponibles: {len(dataset)}")
print(f"Variables de entrada: {len(COLUMNAS_CARACTERISTICAS)}")

print("\nDistribución de clases:")
print(dataset[COLUMNA_OBJETIVO].value_counts().sort_index())


# =====================================================
# DIVISIÓN DE LOS DATOS
# =====================================================

X_entrenamiento_completo, X_prueba, y_entrenamiento_completo, y_prueba = (
    train_test_split(
        X,
        y,
        test_size=0.20,
        random_state=SEMILLA,
        stratify=y
    )
)

X_entrenamiento, X_validacion, y_entrenamiento, y_validacion = (
    train_test_split(
        X_entrenamiento_completo,
        y_entrenamiento_completo,
        test_size=0.20,
        random_state=SEMILLA,
        stratify=y_entrenamiento_completo
    )
)

print("\nDistribución de datos:")
print(f"Entrenamiento: {len(X_entrenamiento)}")
print(f"Validación: {len(X_validacion)}")
print(f"Prueba: {len(X_prueba)}")


# =====================================================
# NORMALIZACIÓN
# =====================================================

escalador = StandardScaler()

X_entrenamiento = escalador.fit_transform(
    X_entrenamiento
)

X_validacion = escalador.transform(
    X_validacion
)

X_prueba = escalador.transform(
    X_prueba
)

# Conv1D necesita una entrada de tres dimensiones:
# registros, pasos y canales.
#
# En este caso:
# 10 variables = 10 pasos
# 1 canal por variable.

X_entrenamiento = X_entrenamiento.reshape(
    -1,
    len(COLUMNAS_CARACTERISTICAS),
    1
)

X_validacion = X_validacion.reshape(
    -1,
    len(COLUMNAS_CARACTERISTICAS),
    1
)

X_prueba = X_prueba.reshape(
    -1,
    len(COLUMNAS_CARACTERISTICAS),
    1
)


# =====================================================
# BALANCEO DE CLASES
# =====================================================

pesos = compute_class_weight(
    class_weight="balanced",
    classes=np.unique(y_entrenamiento),
    y=y_entrenamiento
)

pesos_clases = {
    int(clase): float(peso)
    for clase, peso in zip(
        np.unique(y_entrenamiento),
        pesos
    )
}

print("\nPesos de las clases:")
print(pesos_clases)


# =====================================================
# CONSTRUCCIÓN DE LA RED CNN
# =====================================================

modelo = tf.keras.Sequential([
    tf.keras.layers.Input(
        shape=(
            len(COLUMNAS_CARACTERISTICAS),
            1
        )
    ),

    tf.keras.layers.Conv1D(
        filters=32,
        kernel_size=3,
        padding="same",
        activation="relu"
    ),

    tf.keras.layers.BatchNormalization(),

    tf.keras.layers.MaxPooling1D(
        pool_size=2
    ),

    tf.keras.layers.Conv1D(
        filters=64,
        kernel_size=3,
        padding="same",
        activation="relu"
    ),

    tf.keras.layers.BatchNormalization(),

    tf.keras.layers.GlobalAveragePooling1D(),

    tf.keras.layers.Dense(
        64,
        activation="relu"
    ),

    tf.keras.layers.Dropout(0.30),

    tf.keras.layers.Dense(
        32,
        activation="relu"
    ),

    tf.keras.layers.Dropout(0.20),

    tf.keras.layers.Dense(
        1,
        activation="sigmoid"
    ),
])


# =====================================================
# COMPILACIÓN
# =====================================================

modelo.compile(
    optimizer=tf.keras.optimizers.Adam(
        learning_rate=0.001
    ),

    loss="binary_crossentropy",

    metrics=[
        "accuracy",

        tf.keras.metrics.Precision(
            name="precision"
        ),

        tf.keras.metrics.Recall(
            name="recall"
        ),

        tf.keras.metrics.AUC(
            name="auc_roc",
            curve="ROC"
        ),

        tf.keras.metrics.AUC(
            name="auc_pr",
            curve="PR"
        ),
    ]
)

print("\nArquitectura CNN:")
modelo.summary()


# =====================================================
# CALLBACKS
# =====================================================

RUTA_MODELO = (
    RUTA_SALIDA / "cnn_capacitacion.keras"
)

early_stopping = tf.keras.callbacks.EarlyStopping(
    monitor="val_auc_roc",
    mode="max",
    patience=10,
    restore_best_weights=True,
    verbose=1
)

reduce_lr = tf.keras.callbacks.ReduceLROnPlateau(
    monitor="val_loss",
    factor=0.5,
    patience=4,
    min_lr=0.00001,
    verbose=1
)

guardar_mejor_modelo = tf.keras.callbacks.ModelCheckpoint(
    filepath=str(RUTA_MODELO),
    monitor="val_auc_roc",
    mode="max",
    save_best_only=True,
    verbose=1
)


# =====================================================
# ENTRENAMIENTO
# =====================================================

print("\n==============================================")
print(" INICIANDO ENTRENAMIENTO CNN")
print("==============================================")

historial = modelo.fit(
    X_entrenamiento,
    y_entrenamiento,

    validation_data=(
        X_validacion,
        y_validacion
    ),

    epochs=100,

    batch_size=64,

    class_weight=pesos_clases,

    callbacks=[
        early_stopping,
        reduce_lr,
        guardar_mejor_modelo
    ],

    verbose=1
)

epocas_ejecutadas = len(
    historial.history["loss"]
)


# =====================================================
# CARGAR EL MEJOR MODELO
# =====================================================

modelo = tf.keras.models.load_model(
    RUTA_MODELO,
    compile=False
)

modelo.compile(
    optimizer="adam",
    loss="binary_crossentropy",
    metrics=["accuracy"]
)


# =====================================================
# EVALUACIÓN FINAL
# =====================================================

probabilidades = modelo.predict(
    X_prueba,
    verbose=0
).reshape(-1)

predicciones = (
    probabilidades >= UMBRAL
).astype(int)

accuracy = accuracy_score(
    y_prueba,
    predicciones
)

precision = precision_score(
    y_prueba,
    predicciones,
    zero_division=0
)

recall = recall_score(
    y_prueba,
    predicciones,
    zero_division=0
)

f1 = f1_score(
    y_prueba,
    predicciones,
    zero_division=0
)

auc_roc = roc_auc_score(
    y_prueba,
    probabilidades
)

auc_pr = average_precision_score(
    y_prueba,
    probabilidades
)

matriz = confusion_matrix(
    y_prueba,
    predicciones,
    labels=[0, 1]
)

reporte = classification_report(
    y_prueba,
    predicciones,
    labels=[0, 1],
    target_names=[
        "Riesgo bajo",
        "Riesgo alto"
    ],
    output_dict=True,
    zero_division=0
)


# =====================================================
# GUARDAR ESCALADOR
# =====================================================

joblib.dump(
    escalador,
    RUTA_SALIDA / "escalador_cnn.joblib"
)


# =====================================================
# GUARDAR HISTORIAL
# =====================================================

historial_df = pd.DataFrame(
    historial.history
)

historial_df.index.name = "epoca"

historial_df.to_csv(
    RUTA_SALIDA / "historial_cnn.csv"
)


# =====================================================
# GUARDAR CONFIGURACIÓN
# =====================================================

configuracion = {
    "columnas_caracteristicas": COLUMNAS_CARACTERISTICAS,

    "columna_objetivo": COLUMNA_OBJETIVO,

    "umbral_clasificacion": UMBRAL,

    "clases": {
        "0": "Riesgo bajo",
        "1": "Riesgo alto"
    },

    "semilla": SEMILLA,

    "arquitectura": "CNN 1D",

    "forma_entrada": [
        len(COLUMNAS_CARACTERISTICAS),
        1
    ]
}

with open(
    RUTA_SALIDA / "configuracion_cnn.json",
    "w",
    encoding="utf-8"
) as archivo:
    json.dump(
        configuracion,
        archivo,
        ensure_ascii=False,
        indent=4
    )


# =====================================================
# GUARDAR MÉTRICAS
# =====================================================

metricas = {
    "modelo": "CNN",

    "tensorflow": tf.__version__,

    "registros_totales": int(len(dataset)),

    "registros_entrenamiento": int(
        len(X_entrenamiento)
    ),

    "registros_validacion": int(
        len(X_validacion)
    ),

    "registros_prueba": int(
        len(X_prueba)
    ),

    "caracteristicas": COLUMNAS_CARACTERISTICAS,

    "epocas_ejecutadas": int(
        epocas_ejecutadas
    ),

    "accuracy": float(accuracy),

    "precision": float(precision),

    "recall": float(recall),

    "f1_score": float(f1),

    "auc_roc": float(auc_roc),

    "auc_precision_recall": float(auc_pr),

    "umbral_clasificacion": UMBRAL,

    "matriz_confusion": matriz.tolist(),

    "reporte_clasificacion": reporte,

    "distribucion_original": {
        str(int(clase)): int(cantidad)
        for clase, cantidad in (
            dataset[COLUMNA_OBJETIVO]
            .value_counts()
            .items()
        )
    },

    "pesos_clases": pesos_clases,
}

with open(
    RUTA_SALIDA / "metricas_cnn.json",
    "w",
    encoding="utf-8"
) as archivo:
    json.dump(
        metricas,
        archivo,
        ensure_ascii=False,
        indent=4
    )


# =====================================================
# RESULTADOS
# =====================================================

print("\n==============================================")
print(" RESULTADOS DEL ENTRENAMIENTO CNN")
print("==============================================")

print(f"Exactitud: {accuracy * 100:.2f}%")
print(f"Precisión: {precision * 100:.2f}%")
print(f"Sensibilidad: {recall * 100:.2f}%")
print(f"F1-score: {f1 * 100:.2f}%")
print(f"AUC-ROC: {auc_roc * 100:.2f}%")
print(f"AUC-PR: {auc_pr * 100:.2f}%")

print("\nMatriz de confusión:")
print(matriz)

print("\nReporte de clasificación:")
print(
    classification_report(
        y_prueba,
        predicciones,
        target_names=[
            "Riesgo bajo",
            "Riesgo alto"
        ],
        zero_division=0
    )
)

print("\nArchivos guardados:")
print(" - cnn_capacitacion.keras")
print(" - escalador_cnn.joblib")
print(" - metricas_cnn.json")
print(" - historial_cnn.csv")
print(" - configuracion_cnn.json")

print("\nEntrenamiento CNN finalizado correctamente.")
