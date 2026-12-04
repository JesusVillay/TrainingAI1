
import json
from pathlib import Path

import joblib
import pandas as pd

from sklearn.cluster import KMeans
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score


# ============================================================
# CONFIGURACIÓN
# ============================================================

BASE_DIR = Path(__file__).resolve().parent.parent

RUTA_DATASET = (
    BASE_DIR / "datos_sinteticos" / "dataset_capacitacion.csv"
)

RUTA_SALIDA = BASE_DIR / "modelos_ia" / "entrenados"

RUTA_MODELO = RUTA_SALIDA / "kmeans_capacitacion.joblib"

RUTA_RESULTADOS = (
    RUTA_SALIDA / "resultados_kmeans.csv"
)

RUTA_METRICAS = (
    RUTA_SALIDA / "metricas_kmeans.json"
)

RUTA_SALIDA.mkdir(parents=True, exist_ok=True)


# ============================================================
# VARIABLES UTILIZADAS PARA AGRUPAR
# ============================================================

VARIABLES_ENTRADA = [
    "porcentaje_cumplimiento",
    "cursos_pendientes",
    "dias_para_vencimiento",
    "reprogramaciones",
    "horas_capacitacion",
    "asistencia_porcentaje",
    "promedio_evaluaciones",
]

NUMERO_GRUPOS = 3


# ============================================================
# CARGAR DATASET
# ============================================================

def cargar_dataset():

    if not RUTA_DATASET.exists():
        raise FileNotFoundError(
            f"No se encontró el dataset: {RUTA_DATASET}"
        )

    df = pd.read_csv(RUTA_DATASET)

    columnas_faltantes = [
        columna
        for columna in VARIABLES_ENTRADA
        if columna not in df.columns
    ]

    if columnas_faltantes:
        raise ValueError(
            f"Faltan columnas necesarias: {columnas_faltantes}"
        )

    if "empleado_id" not in df.columns:
        raise ValueError(
            "El dataset no contiene la columna empleado_id."
        )

    if len(df) < NUMERO_GRUPOS:
        raise ValueError(
            "No existen suficientes registros para realizar la agrupación."
        )

    return df


# ============================================================
# PREPARAR INFORMACIÓN
# ============================================================

def preparar_datos(df):

    datos = df[VARIABLES_ENTRADA].copy()

    datos = datos.apply(
        pd.to_numeric,
        errors="coerce"
    )

    if datos.isnull().any().any():
        raise ValueError(
            "Existen valores vacíos o no numéricos en las variables."
        )

    if not datos.map(
        lambda valor: pd.notna(valor) and abs(valor) != float("inf")
    ).all().all():
        raise ValueError(
            "Se encontraron valores infinitos en el dataset."
        )

    return datos


# ============================================================
# ENTRENAR MODELO K-MEANS
# ============================================================

def entrenar_modelo(datos):

    pipeline = Pipeline([
        ("escalador", StandardScaler()),

        ("kmeans", KMeans(
            n_clusters=NUMERO_GRUPOS,
            random_state=42,
            n_init=10
        ))
    ])

    grupos = pipeline.fit_predict(datos)

    datos_escalados = pipeline.named_steps[
        "escalador"
    ].transform(datos)

    modelo = pipeline.named_steps["kmeans"]

    puntuacion_silhouette = silhouette_score(
        datos_escalados,
        grupos,
        sample_size=min(3000, len(datos)),
        random_state=42
    )

    return pipeline, grupos, puntuacion_silhouette


# ============================================================
# IDENTIFICAR PERFILES DE CAPACITACIÓN
# ============================================================

def identificar_perfiles(df, grupos):

    resultados = df.copy()

    resultados["grupo_kmeans"] = grupos

    resumen = resultados.groupby(
        "grupo_kmeans"
    )[VARIABLES_ENTRADA].mean()

    # Ordenar los grupos según su porcentaje de cumplimiento.
    # El grupo con menor cumplimiento recibe el perfil
    # de atención prioritaria.

    grupos_ordenados = resumen[
        "porcentaje_cumplimiento"
    ].sort_values().index.tolist()

    nombres_perfiles = {
        grupos_ordenados[0]: "Atención prioritaria",
        grupos_ordenados[1]: "Requiere seguimiento",
        grupos_ordenados[2]: "Avance favorable",
    }

    resultados["perfil_capacitacion"] = (
        resultados["grupo_kmeans"].map(nombres_perfiles)
    )

    return resultados, resumen, nombres_perfiles


# ============================================================
# GUARDAR RESULTADOS
# ============================================================

def guardar_resultados(
    pipeline,
    resultados,
    resumen,
    nombres_perfiles,
    silhouette
):

    columnas_resultado = [
        "empleado_id",
        "grupo_kmeans",
        "perfil_capacitacion",
    ] + VARIABLES_ENTRADA

    resultados[columnas_resultado].to_csv(
        RUTA_RESULTADOS,
        index=False,
        encoding="utf-8-sig"
    )

    # Guardar modelo y configuración.

    paquete_modelo = {
        "pipeline": pipeline,
        "variables": VARIABLES_ENTRADA,
        "numero_grupos": NUMERO_GRUPOS,
        "nombres_perfiles": nombres_perfiles,
    }

    joblib.dump(
        paquete_modelo,
        RUTA_MODELO
    )

    # Preparar resumen de cada grupo.

    resumen_json = []

    for grupo, valores in resumen.iterrows():

        cantidad = int(
            (resultados["grupo_kmeans"] == grupo).sum()
        )

        resumen_json.append({
            "grupo": int(grupo),
            "perfil": nombres_perfiles[grupo],
            "cantidad": cantidad,
            "porcentaje": round(
                cantidad / len(resultados) * 100,
                2
            ),
            "promedios": {
                variable: round(float(valores[variable]), 2)
                for variable in VARIABLES_ENTRADA
            }
        })

    metricas = {
        "algoritmo": "K-Means",
        "numero_grupos": NUMERO_GRUPOS,
        "total_registros": len(resultados),
        "variables_utilizadas": VARIABLES_ENTRADA,
        "silhouette_score": round(
            float(silhouette),
            4
        ),
        "grupos": resumen_json,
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
            indent=4
        )

    return metricas


# ============================================================
# FUNCIÓN PRINCIPAL
# ============================================================

def main():

    print("\n" + "=" * 60)
    print("       TRAININGAI - ENTRENAMIENTO K-MEANS")
    print("=" * 60)

    print("\n1. Cargando dataset...")

    df = cargar_dataset()

    print(f"   Registros encontrados: {len(df)}")

    print("\n2. Preparando variables...")

    datos = preparar_datos(df)

    print(f"   Variables utilizadas: {len(VARIABLES_ENTRADA)}")

    print("\n3. Entrenando modelo K-Means...")

    pipeline, grupos, silhouette = entrenar_modelo(datos)

    print("   Entrenamiento finalizado.")

    print("\n4. Identificando perfiles...")

    resultados, resumen, nombres_perfiles = (
        identificar_perfiles(df, grupos)
    )

    print("\n5. Guardando resultados...")

    metricas = guardar_resultados(
        pipeline,
        resultados,
        resumen,
        nombres_perfiles,
        silhouette
    )

    print("\n" + "=" * 60)
    print("             RESULTADOS DEL ANÁLISIS")
    print("=" * 60)

    print(
        f"\nRegistros analizados: {metricas['total_registros']}"
    )

    print(
        f"Grupos identificados: {metricas['numero_grupos']}"
    )

    print(
        f"Coeficiente Silhouette: {metricas['silhouette_score']}"
    )

    for grupo in metricas["grupos"]:

        print("\n----------------------------------------")

        print(f"Grupo: {grupo['grupo']}")

        print(f"Perfil: {grupo['perfil']}")

        print(f"Cantidad: {grupo['cantidad']}")

        print(f"Porcentaje: {grupo['porcentaje']}%")

        print("Promedios:")

        for variable, valor in grupo["promedios"].items():

            print(f"   {variable}: {valor}")

    print("\n" + "=" * 60)
    print("             ARCHIVOS GENERADOS")
    print("=" * 60)

    print(f"\nModelo: {RUTA_MODELO}")

    print(f"Resultados: {RUTA_RESULTADOS}")

    print(f"Métricas: {RUTA_METRICAS}")

    print("\nProceso de K-Means completado correctamente.")


if __name__ == "__main__":

    try:
        main()

    except Exception as error:

        print("\nERROR DURANTE EL ENTRENAMIENTO:")

        print(error)
