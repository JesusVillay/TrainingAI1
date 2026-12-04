
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler


# ============================================================
# CONFIGURACIÓN
# ============================================================

BASE_DIR = Path(__file__).resolve().parents[1]

RUTA_DATASET = BASE_DIR / "datos_sinteticos" / "dataset_capacitacion.csv"
RUTA_MODELO = BASE_DIR / "modelos_ia" / "entrenados" / "pca_capacitacion.joblib"
RUTA_METRICAS = BASE_DIR / "modelos_ia" / "entrenados" / "metricas_pca.json"
RUTA_RESULTADOS = BASE_DIR / "modelos_ia" / "entrenados" / "resultados_pca.csv"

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
    "promedio_evaluaciones",
]


# ============================================================
# ENTRENAMIENTO PCA
# ============================================================

def entrenar_pca():

    print("\n" + "=" * 60)
    print("       TRAININGAI - ANÁLISIS PCA")
    print("=" * 60)

    # 1. Cargar dataset
    print("\n1. Cargando dataset...")

    if not RUTA_DATASET.exists():
        raise FileNotFoundError(
            f"No se encontró el dataset: {RUTA_DATASET}"
        )

    datos = pd.read_csv(RUTA_DATASET)

    print(f"   Registros encontrados: {len(datos)}")

    # 2. Validar variables
    print("\n2. Preparando variables...")

    faltantes = [
        variable
        for variable in VARIABLES_ENTRADA
        if variable not in datos.columns
    ]

    if faltantes:
        raise ValueError(
            f"Faltan variables en el dataset: {faltantes}"
        )

    X = datos[VARIABLES_ENTRADA].copy()

    X = X.replace([np.inf, -np.inf], np.nan)

    if X.isnull().any().any():
        raise ValueError(
            "Se encontraron valores nulos o infinitos en el dataset."
        )

    print(f"   Variables utilizadas: {len(VARIABLES_ENTRADA)}")

    # 3. Estandarizar datos
    print("\n3. Estandarizando variables...")

    escalador = StandardScaler()
    X_escalado = escalador.fit_transform(X)

    print("   Estandarización completada.")

    # 4. Aplicar PCA
    print("\n4. Aplicando PCA...")

    pca = PCA(
        n_components=2,
        random_state=42
    )

    componentes = pca.fit_transform(X_escalado)

    varianza = pca.explained_variance_ratio_
    varianza_acumulada = float(np.sum(varianza))

    print("   Componentes generados: 2")
    print(f"   Varianza componente 1: {varianza[0] * 100:.2f}%")
    print(f"   Varianza componente 2: {varianza[1] * 100:.2f}%")
    print(f"   Varianza acumulada: {varianza_acumulada * 100:.2f}%")

    # 5. Obtener grupos de K-Means
    print("\n5. Recuperando grupos de K-Means...")

    ruta_kmeans = (
        BASE_DIR
        / "modelos_ia"
        / "entrenados"
        / "kmeans_capacitacion.joblib"
    )

    if not ruta_kmeans.exists():
        raise FileNotFoundError(
            "No se encontró el modelo K-Means entrenado."
        )

    datos_kmeans = joblib.load(ruta_kmeans)

    pipeline_kmeans = datos_kmeans["pipeline"]
    variables_kmeans = datos_kmeans["variables"]

    grupos = pipeline_kmeans.predict(
        datos[variables_kmeans]
    )

    print(f"   Grupos identificados: {len(np.unique(grupos))}")

    # 6. Crear resultados
    print("\n6. Generando resultados...")

    resultados = pd.DataFrame({
        "empleado_id": datos["empleado_id"],
        "componente_1": componentes[:, 0],
        "componente_2": componentes[:, 1],
        "grupo_kmeans": grupos
    })

    # 7. Guardar modelo y resultados
    print("\n7. Guardando archivos...")

    RUTA_MODELO.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    modelo = {
        "escalador": escalador,
        "pca": pca,
        "variables": VARIABLES_ENTRADA,
        "numero_componentes": 2,
    }

    joblib.dump(modelo, RUTA_MODELO)

    resultados.to_csv(
        RUTA_RESULTADOS,
        index=False,
        encoding="utf-8-sig"
    )

    metricas = {
        "algoritmo": "PCA",
        "total_registros": int(len(datos)),
        "numero_variables_originales": len(VARIABLES_ENTRADA),
        "numero_componentes": 2,
        "varianza_componente_1": round(float(varianza[0]), 6),
        "varianza_componente_2": round(float(varianza[1]), 6),
        "varianza_acumulada": round(varianza_acumulada, 6),
        "varianza_acumulada_porcentaje": round(
            varianza_acumulada * 100, 2
        ),
        "grupos_kmeans": int(len(np.unique(grupos))),
        "variables_utilizadas": VARIABLES_ENTRADA
    }

    with open(
        RUTA_METRICAS,
        "w",
        encoding="utf-8"
    ) as archivo:
        json.dump(
            metricas,
            archivo,
            indent=4,
            ensure_ascii=False
        )

    # 8. Mostrar resumen
    print("\n" + "=" * 60)
    print("             RESULTADOS PCA")
    print("=" * 60)

    print(f"\nRegistros procesados: {len(datos)}")
    print(f"Variables originales: {len(VARIABLES_ENTRADA)}")
    print(f"Componentes principales: 2")
    print(f"Varianza acumulada: {varianza_acumulada * 100:.2f}%")

    print("\nDistribución por grupo:")

    distribucion = resultados["grupo_kmeans"].value_counts().sort_index()

    for grupo, cantidad in distribucion.items():
        porcentaje = cantidad / len(resultados) * 100

        print(
            f"   Grupo {grupo}: {cantidad} registros "
            f"({porcentaje:.2f}%)"
        )

    print("\nArchivos generados:")
    print(f"   Modelo: {RUTA_MODELO}")
    print(f"   Métricas: {RUTA_METRICAS}")
    print(f"   Resultados: {RUTA_RESULTADOS}")

    print("\nEntrenamiento PCA completado correctamente.")


if __name__ == "__main__":
    entrenar_pca()
