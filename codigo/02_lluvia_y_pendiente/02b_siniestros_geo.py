"""
Paso 2b - Convertir los siniestros depurados en una capa de puntos.

Qué hace:
    1. Lee la base de siniestralidad depurada (79.395 registros, 2022-2024; ya sin duplicados).
    2. Convierte la fecha "01/ene/2022" a fecha real.
    3. Crea las variables de gravedad:
           grave        = 1 si hubo heridos o muertos, 0 si fue solo daños
           con_victimas = 1 si BASE_ANALISIS = "CON VICTIMAS" (columna que
                          marca la depuración, ver datos/siniestros/depurados/)
       Los duplicados ya fueron eliminados en la depuración.
    4. Crea los puntos con Latitud/Longitud (WGS84, EPSG:4326) y los
       proyecta a EPSG:3116 (metros), igual que las estaciones.
    5. Quita los puntos que caen por fuera de un rectángulo amplio alrededor
       de Medellín (coordenadas mal digitadas).

BASE DE ANÁLISIS - siniestros con víctimas (heridos o muertos):
    Los siniestros de "SOLO DAÑOS" solo están completos en 2022 (13.058);
    en 2023 hay 85 y en 2024 ninguno, porque desde 2023 la base solo trae
    siniestros con víctimas. Para que los tres años sean comparables, todos
    los análisis usan los siniestros con víctimas (con_victimas = 1).
    Los "solo daños" se conservan en la capa SOLO para el modelo A del paso 4
    (¿el choque tiene víctimas o solo daños?), que usa únicamente 2022.

Entrada:
    datos/siniestros/depurados/BD_2022-2024_siniestralidad_depurados.csv

Salida:
    datos/procesados/siniestros.gpkg

Uso:
    python codigo/02_lluvia_y_pendiente/02b_siniestros_geo.py
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
ENTRADA = RAIZ / "datos" / "siniestros" / "depurados" / "BD_2022-2024_siniestralidad_depurados.csv"
CARPETA_SALIDA = RAIZ / "datos" / "procesados"
CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)

MESES = {"ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
         "jul": 7, "ago": 8, "sep": 9, "oct": 10, "nov": 11, "dic": 12}

# Rectángulo amplio que contiene a Medellín y sus 5 corregimientos (grados)
LAT_MIN, LAT_MAX = 6.10, 6.40
LON_MIN, LON_MAX = -75.75, -75.45

# Columnas que se conservan y su nombre nuevo (más corto, sin tildes)
COLUMNAS = {
    "FECHA_INCIDENTE": "fecha_texto",
    "HORA_INCIDENTE": "hora",
    "CLASE_INCIDENTE": "clase",
    "GRAVEDAD_INCIDENTE": "gravedad",
    "Diseño": "diseno_via",
    "DESC_CONDICIONES_VIA1": "condicion_via",
    "Codigo Comuna Planeacion": "cod_comuna",
    "Comuna Planeacion": "comuna",
    "Codigo Barrio Planeacion": "cod_barrio",
    "Barrio Planeacion": "barrio",
    "Latitud": "latitud",
    "Longitud": "longitud",
    "BASE_ANALISIS": "base_analisis",
}


def leer_fecha(texto: str) -> pd.Timestamp:
    """'01/ene/2022' -> Timestamp(2022-01-01)."""
    dia, mes, anio = texto.strip().split("/")
    return pd.Timestamp(int(anio), MESES[mes.lower()[:3]], int(dia))


if __name__ == "__main__":
    df = pd.read_csv(ENTRADA, sep=";", encoding="latin1", dtype=str)
    df = df[list(COLUMNAS)].rename(columns=COLUMNAS)
    n_inicial = len(df)

    # 2. fecha
    df["fecha"] = df["fecha_texto"].map(leer_fecha)
    df["anio"] = df["fecha"].dt.year
    df["mes"] = df["fecha"].dt.month
    df = df.drop(columns="fecha_texto")

    # 3. gravedad binaria y base de análisis
    df["grave"] = df["gravedad"].isin(["HERIDO", "MUERTO"]).astype(int)
    df["con_victimas"] = (df["base_analisis"] == "CON VICTIMAS").astype(int)

    # 4. coordenadas (pueden venir con coma decimal)
    for col in ["latitud", "longitud"]:
        df[col] = pd.to_numeric(df[col].str.replace(",", "."), errors="coerce")

    # 5. filtro espacial: dentro del rectángulo de Medellín
    dentro = (df["latitud"].between(LAT_MIN, LAT_MAX)
              & df["longitud"].between(LON_MIN, LON_MAX))
    df = df[dentro].reset_index(drop=True)
    df.insert(0, "id_siniestro", range(1, len(df) + 1))

    gdf = gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["longitud"], df["latitud"]),
        crs="EPSG:4326",
    ).to_crs("EPSG:3116")

    gdf.to_file(CARPETA_SALIDA / "siniestros.gpkg", driver="GPKG")

    print(f"Siniestros depurados:                {n_inicial:,}")
    print(f"Quitados por coordenadas fuera:      {n_inicial - len(gdf):,}")
    print(f"Siniestros en la capa:               {len(gdf):,}")
    print("Gravedad:")
    print(gdf["gravedad"].value_counts().to_string())
    print("\nPor año (la base de análisis son los siniestros con víctimas):")
    print(pd.crosstab(gdf["anio"], gdf["gravedad"], margins=True, margins_name="Total").to_string())
    print(f"\nBase de análisis (con víctimas): {gdf['con_victimas'].sum():,}")
