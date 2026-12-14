"""
Paso 2a - Consolidar la lluvia diaria de las estaciones SIATA (2022-2024).

Qué hace:
    1. Lee el inventario de estaciones (tabla del Word EstacionesSIATA.docx)
       y se queda con las 81 estaciones SIATA, que son las que tienen serie.
    2. Lee las 81 series diarias directamente del ZIP (sin descomprimirlo).
    3. Recorta al periodo de estudio: 2022-01-01 a 2024-12-31.
    4. Calcula, por estación, qué porcentaje de días tiene dato.
    5. Guarda:
        - la lluvia diaria en formato largo (una fila = estación + día)
        - las estaciones como capa de puntos (GeoPackage) en EPSG:3116

Por qué EPSG:3116 (MAGNA-SIRGAS / Colombia Bogotá):
    es un sistema proyectado en metros, así que las distancias que se usan
    después en la interpolación IDW quedan en metros y no en grados.

Entradas (datos/estaciones_pluviometricas/):
    EstacionesSIATA.docx
    ANEXO_1_SERIES_TOTALES_SIATA.zip

Salidas (datos/procesados/):
    lluvia_diaria_estaciones.csv   columnas: codigo, fecha, lluvia_mm
    estaciones_siata.gpkg          puntos con nombre, coordenadas y % de días con dato

Uso (desde la carpeta raíz del repositorio o desde cualquier otra):
    pip install pandas geopandas python-docx
    python codigo/02_lluvia_y_pendiente/02a_lluvia_estaciones.py
"""

import re
import zipfile
from pathlib import Path

import docx
import geopandas as gpd
import pandas as pd

# ------------------------------------------------------------ rutas ---
RAIZ = Path(__file__).resolve().parents[2]               # carpeta del repositorio
CARPETA_ESTACIONES = RAIZ / "datos" / "estaciones_pluviometricas"
CARPETA_SALIDA = RAIZ / "datos" / "procesados"
CARPETA_SALIDA.mkdir(parents=True, exist_ok=True)

ARCHIVO_WORD = CARPETA_ESTACIONES / "EstacionesSIATA.docx"
ARCHIVO_ZIP = CARPETA_ESTACIONES / "ANEXO_1_SERIES_TOTALES_SIATA.zip"

FECHA_INICIO = pd.Timestamp("2022-01-01")
FECHA_FIN = pd.Timestamp("2024-12-31")
N_DIAS = (FECHA_FIN - FECHA_INICIO).days + 1             # 1.096 días


# --------------------------------------------- 1. inventario de estaciones ---
def leer_inventario() -> pd.DataFrame:
    """Lee la tabla del Word y devuelve solo las estaciones SIATA."""
    tabla = docx.Document(ARCHIVO_WORD).tables[0]
    filas = [[celda.text.strip() for celda in fila.cells] for fila in tabla.rows]
    inv = pd.DataFrame(filas[1:], columns=filas[0])

    inv = inv[inv["Entidad"] == "SIATA"].copy()
    inv = inv.rename(columns={"Codigo": "codigo", "Nombre": "nombre",
                              "Latitud": "latitud", "Longitud": "longitud"})
    inv["codigo"] = inv["codigo"].astype(int)
    # algunas coordenadas podrían venir con coma decimal
    for col in ["latitud", "longitud"]:
        inv[col] = inv[col].str.replace(",", ".").astype(float)
    return inv[["codigo", "nombre", "latitud", "longitud"]]


# ------------------------------------------------- 2. series de lluvia ---
def leer_series() -> pd.DataFrame:
    """Lee los 81 CSV del ZIP y devuelve la lluvia diaria 2022-2024."""
    series = []
    with zipfile.ZipFile(ARCHIVO_ZIP) as z:
        for nombre in z.namelist():
            if not nombre.endswith(".csv"):
                continue
            with z.open(nombre) as f:
                # Columnas del CSV: CodigoEstacion, NombreEstacion, Fecha, Valor, Dias lluvia
                # ("Dias lluvia" es una fórmula de Excel sin calcular; no se usa)
                df = pd.read_csv(f, usecols=["CodigoEstacion", "Fecha", "Valor"])
            series.append(df)

    lluvia = pd.concat(series, ignore_index=True)
    lluvia.columns = ["codigo", "fecha", "lluvia_mm"]
    # la fecha viene como "14/08/2012 0:00" (día/mes/año)
    lluvia["fecha"] = pd.to_datetime(lluvia["fecha"].str.split().str[0], format="%d/%m/%Y")
    lluvia["lluvia_mm"] = pd.to_numeric(lluvia["lluvia_mm"], errors="coerce")

    # 3. periodo de estudio y valores físicamente posibles
    lluvia = lluvia[(lluvia["fecha"] >= FECHA_INICIO) & (lluvia["fecha"] <= FECHA_FIN)]
    lluvia = lluvia[lluvia["lluvia_mm"].between(0, 300)]   # >300 mm/día se toma como error
    # si un día está repetido en una estación, se deja uno solo
    lluvia = lluvia.drop_duplicates(["codigo", "fecha"])
    return lluvia.sort_values(["codigo", "fecha"]).reset_index(drop=True)


# ----------------------------------------------------------- principal ---
if __name__ == "__main__":
    inventario = leer_inventario()
    lluvia = leer_series()

    # 4. cobertura: % de los 1.096 días con dato en cada estación
    cobertura = (lluvia.groupby("codigo").size() / N_DIAS * 100).rename("pct_dias_con_dato")
    lluvia_media = lluvia.groupby("codigo")["lluvia_mm"].mean().rename("lluvia_media_mm_dia")
    estaciones = (inventario
                  .merge(cobertura, on="codigo", how="left")
                  .merge(lluvia_media, on="codigo", how="left"))
    estaciones["pct_dias_con_dato"] = estaciones["pct_dias_con_dato"].fillna(0).round(1)

    # 5. capa de puntos: se crean en WGS84 (EPSG:4326) y se proyectan a EPSG:3116
    estaciones = gpd.GeoDataFrame(
        estaciones,
        geometry=gpd.points_from_xy(estaciones["longitud"], estaciones["latitud"]),
        crs="EPSG:4326",
    ).to_crs("EPSG:3116")

    lluvia.to_csv(CARPETA_SALIDA / "lluvia_diaria_estaciones.csv", index=False)
    estaciones.to_file(CARPETA_SALIDA / "estaciones_siata.gpkg", driver="GPKG")

    # resumen en pantalla
    print(f"Estaciones SIATA en el inventario:     {len(inventario)}")
    print(f"Estaciones con algún dato 2022-2024:   {(estaciones['pct_dias_con_dato'] > 0).sum()}")
    print(f"Estaciones con >= 80 % de días:        {(estaciones['pct_dias_con_dato'] >= 80).sum()}")
    print(f"Registros estación-día:                {len(lluvia):,}")
    dias_con_dato = lluvia.groupby("fecha")["codigo"].count()
    print(f"Estaciones con dato por día:           mín {dias_con_dato.min()}, "
          f"mediana {dias_con_dato.median():.0f}, máx {dias_con_dato.max()}")
    print(f"Días del periodo sin ninguna estación: {N_DIAS - dias_con_dato.size}")
