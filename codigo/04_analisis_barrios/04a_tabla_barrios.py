"""
Paso 4a - Tabla por barrio: siniestros, pendiente, lluvia y "exceso con lluvia".

Se trabaja con los 267 barrios URBANOS y con los siniestros CON VÍCTIMAS
(heridos o muertos), porque son los únicos registrados igual en 2022, 2023 y
2024 (los de "solo daños" solo existen en 2022, ver paso 3).

Variables que se calculan por barrio:
    n_victimas            siniestros con víctimas 2022-2024
    n_muertos             siniestros con muertos
    area_km2              área del barrio
    densidad              siniestros con víctimas por km² por año
    pendiente_media_pct   pendiente media del terreno (paso 1f)
    elevacion_media_m     elevación media (paso 1f)
    lluvia_anual_mm       lluvia media anual en el centroide (IDW del paso 1c)

    Índice de sensibilidad a la lluvia (z_lluvia):
        O = siniestros del barrio que ocurrieron en día lluvioso
        E = los que se esperarían si la lluvia no influyera
          = suma por año de (siniestros del año) x (% de días lluviosos de ese año en el barrio)
        z_lluvia = (O - E) / raíz( suma n*p*(1-p) )
    Es un puntaje z (como en estadística básica): 0 = la lluvia no cambia nada,
    positivo = el barrio tiene más siniestros en días lluviosos de lo esperado,
    > 1,96 = exceso significativo. Se usa z y no el porcentaje porque en los
    barrios con pocos siniestros el porcentaje varía mucho por azar; el z ya
    tiene en cuenta cuántos siniestros hay.

Entradas (datos/procesados/):
    siniestros_preparados.gpkg, barrios.gpkg, estaciones_siata.gpkg,
    lluvia_diaria_estaciones.csv

Salida:
    datos/procesados/barrios_analisis.gpkg
    codigo/04_analisis_barrios/barrios_analisis.csv   (misma tabla, sin geometría)

Uso:
    python codigo/04_analisis_barrios/04a_tabla_barrios.py
"""

import sys
from importlib import import_module
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
sys.path.insert(0, str(RAIZ / "codigo" / "01_preparacion"))
idw = import_module("01c_lluvia_siniestros_idw").idw

if __name__ == "__main__":
    s = gpd.read_file(CARPETA / "siniestros_preparados.gpkg")
    barrios = gpd.read_file(CARPETA / "barrios.gpkg")
    barrios = barrios[barrios["tipo"] == "urbano"].reset_index(drop=True)
    estaciones = gpd.read_file(CARPETA / "estaciones_siata.gpkg").set_index("codigo")
    lluvia = pd.read_csv(CARPETA / "lluvia_diaria_estaciones.csv", parse_dates=["fecha"])

    v = s[(s["con_victimas"] == 1) & (s["tipo"] == "urbano")]       # base de análisis

    # ---------------- lluvia diaria en el centroide de cada barrio (IDW) ---
    xy = np.column_stack([barrios.centroid.x, barrios.centroid.y])
    suma_mm = np.zeros(len(barrios))
    lluviosos = {}                        # año -> conteo de días lluviosos por barrio
    dias = {}
    for fecha, d in lluvia.groupby("fecha"):
        e = estaciones.loc[d["codigo"]]
        valores, _ = idw(np.column_stack([e.geometry.x, e.geometry.y]),
                         d["lluvia_mm"].to_numpy(), xy)
        suma_mm += valores
        lluviosos[fecha.year] = lluviosos.get(fecha.year, 0) + (valores > 1.0)
        dias[fecha.year] = dias.get(fecha.year, 0) + 1
    n_dias = sum(dias.values())
    barrios["lluvia_anual_mm"] = (suma_mm / n_dias * 365.25).round(0)
    p_lluvia = pd.DataFrame({anio: lluviosos[anio] / dias[anio] for anio in dias},
                            index=barrios["cod_barrio_cat"])          # filas: barrio, columnas: año

    # ---------------------------------------------- conteos por barrio ---
    cod = "cod_barrio_cat"
    n = v.groupby(cod).size()
    n_anio = v.groupby([cod, "anio"]).size().unstack(fill_value=0).reindex(columns=p_lluvia.columns, fill_value=0)
    O = v.groupby(cod)["dia_lluvioso"].sum()
    n_anio = n_anio.reindex(p_lluvia.index, fill_value=0)
    E = (n_anio * p_lluvia).sum(axis=1)
    var = (n_anio * p_lluvia * (1 - p_lluvia)).sum(axis=1)

    t = pd.DataFrame(index=p_lluvia.index)
    t["n_victimas"] = n.reindex(t.index, fill_value=0)
    t["n_muertos"] = v[v["gravedad"] == "MUERTO"].groupby(cod).size().reindex(t.index, fill_value=0)
    t["obs_lluvioso"] = O.reindex(t.index, fill_value=0)
    t["esp_lluvioso"] = E.round(2)
    t["z_lluvia"] = ((t["obs_lluvioso"] - E) / np.sqrt(var.replace(0, np.nan))).round(3)
    t["pct_dias_lluviosos"] = (p_lluvia.mean(axis=1) * 100).round(1)

    barrios = barrios.merge(t, left_on=cod, right_index=True, how="left")
    anios = len(dias)
    barrios["densidad"] = (barrios["n_victimas"] / barrios["area_km2"] / anios).round(2)
    barrios["log_densidad"] = np.log1p(barrios["densidad"]).round(4)

    columnas = ["cod_barrio_cat", "barrio_cat", "cod_comuna_cat", "comuna_cat", "area_km2",
                "n_victimas", "n_muertos", "densidad", "log_densidad", "pendiente_media_pct",
                "terreno_barrio", "elevacion_media_m", "lluvia_anual_mm", "pct_dias_lluviosos",
                "obs_lluvioso", "esp_lluvioso", "z_lluvia", "geometry"]
    barrios = barrios[columnas]
    barrios.to_file(CARPETA / "barrios_analisis.gpkg", driver="GPKG")
    barrios.drop(columns="geometry").to_csv(AQUI / "barrios_analisis.csv", index=False)

    # ---------------------------------------------------------- resumen ---
    print(f"Barrios urbanos: {len(barrios)}; siniestros con víctimas: {len(v):,}")
    print(barrios[["n_victimas", "densidad", "pendiente_media_pct", "lluvia_anual_mm",
                   "z_lluvia"]].describe().round(2).to_string())
    print(f"\nBarrios sin siniestros con víctimas: {(barrios['n_victimas'] == 0).sum()}")
    print(f"Barrios con exceso significativo con lluvia (z > 1,96): {(barrios['z_lluvia'] > 1.96).sum()}")
    print(f"Barrios con defecto significativo (z < -1,96): {(barrios['z_lluvia'] < -1.96).sum()}")
    print(f"Correlación pendiente - z_lluvia: {barrios[['pendiente_media_pct', 'z_lluvia']].corr().iloc[0, 1]:.3f}")
    print(f"Correlación pendiente - log densidad: {barrios[['pendiente_media_pct', 'log_densidad']].corr().iloc[0, 1]:.3f}")
