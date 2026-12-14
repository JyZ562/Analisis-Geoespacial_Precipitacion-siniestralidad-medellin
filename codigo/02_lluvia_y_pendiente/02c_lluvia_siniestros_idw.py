"""
Paso 2c - Asignar a cada siniestro la lluvia de su día con IDW.

Idea:
    La lluvia solo se mide en las estaciones. Para saber cuánto llovió en el
    punto y el día de cada siniestro se interpola con IDW (Inverse Distance
    Weighted, tema "Spatial interpolation" del curso):

        lluvia(punto) = suma( w_i * lluvia_i ) / suma( w_i ),   w_i = 1 / d_i^p

    d_i = distancia (m) del siniestro a la estación i, p = 2 (potencia usual).
    Las estaciones cercanas pesan mucho más que las lejanas.

Decisiones:
    - Se hace día por día: para cada fecha solo se usan las estaciones que
      tienen dato ese día.
    - Se usan las K = 6 estaciones más cercanas. Así no influyen estaciones
      lejanas del inventario (p. ej. Samaná o Guatapé, a más de 40 km).
    - Día lluvioso: lluvia > 1 mm, el mismo criterio de la columna
      "Dias lluvia" de los archivos del SIATA.

Entradas (datos/procesados/):
    siniestros.gpkg                 (paso 2b)
    estaciones_siata.gpkg           (paso 2a)
    lluvia_diaria_estaciones.csv    (paso 2a)

Salida:
    datos/procesados/siniestros_lluvia.gpkg
        = siniestros.gpkg + columnas:
          lluvia_mm         lluvia interpolada del día (mm)
          dia_lluvioso      1 si lluvia_mm > 1, 0 si no
          dist_estacion_m   distancia a la estación más cercana usada

Uso:
    python codigo/02_lluvia_y_pendiente/02c_lluvia_siniestros_idw.py
"""

from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "datos" / "procesados"

K_VECINOS = 6          # estaciones usadas en cada interpolación
POTENCIA = 2           # p del IDW
UMBRAL_LLUVIA = 1.0    # mm; > 1 mm = día lluvioso


def idw(xy_estaciones, valores, xy_puntos, k=K_VECINOS, p=POTENCIA):
    """Interpola por IDW los valores de las estaciones en los puntos.

    Devuelve (valores interpolados, distancia a la estación más cercana).
    """
    k = min(k, len(valores))
    arbol = cKDTree(xy_estaciones)                 # búsqueda rápida de vecinos
    dist, idx = arbol.query(xy_puntos, k=k)
    dist = np.atleast_2d(dist)
    idx = np.atleast_2d(idx)
    dist = np.maximum(dist, 1.0)                   # evita dividir por 0 (punto sobre la estación)
    w = 1.0 / dist ** p
    interpolado = (w * valores[idx]).sum(axis=1) / w.sum(axis=1)
    return interpolado, dist[:, 0]


if __name__ == "__main__":
    siniestros = gpd.read_file(CARPETA / "siniestros.gpkg")
    estaciones = gpd.read_file(CARPETA / "estaciones_siata.gpkg")
    lluvia = pd.read_csv(CARPETA / "lluvia_diaria_estaciones.csv", parse_dates=["fecha"])
    siniestros["fecha"] = pd.to_datetime(siniestros["fecha"])

    # coordenadas en metros (EPSG:3116)
    xy_est = pd.DataFrame({"x": estaciones.geometry.x.to_numpy(),
                           "y": estaciones.geometry.y.to_numpy()},
                          index=estaciones["codigo"].to_numpy())
    siniestros["x"] = siniestros.geometry.x
    siniestros["y"] = siniestros.geometry.y

    siniestros["lluvia_mm"] = np.nan
    siniestros["dist_estacion_m"] = np.nan

    # interpolación día por día
    lluvia_por_dia = dict(tuple(lluvia.groupby("fecha")))
    for fecha, grupo in siniestros.groupby("fecha"):
        datos_dia = lluvia_por_dia.get(fecha)
        if datos_dia is None or datos_dia.empty:
            continue                                # día sin datos: queda NaN
        xy = xy_est.loc[datos_dia["codigo"]].to_numpy()
        valores, dist = idw(xy, datos_dia["lluvia_mm"].to_numpy(),
                            grupo[["x", "y"]].to_numpy())
        siniestros.loc[grupo.index, "lluvia_mm"] = valores.round(2)
        siniestros.loc[grupo.index, "dist_estacion_m"] = dist.round(0)

    siniestros["dia_lluvioso"] = (siniestros["lluvia_mm"] > UMBRAL_LLUVIA).astype(int)
    siniestros = siniestros.drop(columns=["x", "y"])
    siniestros.to_file(CARPETA / "siniestros_lluvia.gpkg", driver="GPKG")

    # ---------------------------------------------------------- resumen ---
    # (la lluvia se interpola para todos; el resumen es de la base de análisis)
    print(f"Siniestros con lluvia interpolada:  {siniestros['lluvia_mm'].notna().sum():,} "
          f"de {len(siniestros):,}")
    siniestros = siniestros[siniestros["con_victimas"] == 1]
    print(f"Base de análisis (con víctimas):     {len(siniestros):,}")
    print(f"Siniestros en día lluvioso (>1 mm): {siniestros['dia_lluvioso'].sum():,} "
          f"({siniestros['dia_lluvioso'].mean():.1%})")
    print(f"Distancia a la estación más cercana: mediana "
          f"{siniestros['dist_estacion_m'].median():,.0f} m, máx "
          f"{siniestros['dist_estacion_m'].max():,.0f} m")

    # Chequeo de coherencia: el agente de tránsito anota si la vía estaba
    # húmeda o seca. Si la interpolación es razonable, la vía "Humeda" debería
    # aparecer más en los días lluviosos.
    reportados = siniestros[siniestros["condicion_via"].isin(["Seca", "Humeda"])]
    tabla = pd.crosstab(reportados["dia_lluvioso"], reportados["condicion_via"],
                        normalize="index").mul(100).round(1)
    tabla.index = tabla.index.map({0: "día seco", 1: "día lluvioso"})
    print("\nCondición de la vía reportada (% por fila):")
    print(tabla.to_string())
