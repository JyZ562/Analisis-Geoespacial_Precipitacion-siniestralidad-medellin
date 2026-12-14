"""
Paso 5a - Tabla por barrio: siniestros, pendiente, lluvia y "exceso con lluvia".

Se trabaja con los 267 barrios URBANOS y con los siniestros CON VÍCTIMAS
(heridos o muertos), porque son los únicos registrados igual en 2022, 2023 y
2024 (los de "solo daños" solo existen en 2022, ver paso 4).

Variables que se calculan por barrio:
    n_victimas            siniestros con víctimas 2022-2024
    n_muertos             siniestros con muertos
    area_km2              área del barrio
    densidad              siniestros con víctimas por km² por año
    pendiente_media_pct   pendiente media del terreno (paso 2f)
    elevacion_media_m     elevación media (paso 2f)
    lluvia_anual_mm       lluvia media anual en el centroide (IDW del paso 2c)

    pct_siniestros_lluvioso  % de los siniestros del barrio que ocurrió en día lluvioso
    pct_dias_lluviosos       % de los días 2022-2024 que llovió (> 1 mm) en el barrio

    Exceso con lluvia (exceso_pp):
        exceso_pp = pct_siniestros_lluvioso - pct_dias_lluviosos   (puntos porcentuales)
        0 = la lluvia no cambia nada; positivo = el barrio tiene más siniestros
        en días lluviosos de lo que le tocaría por cuántos días llueve.
    En los barrios con pocos siniestros este porcentaje varía mucho por azar
    (p. ej. con 5 siniestros, uno más en día lluvioso son 20 puntos). Por eso
    los análisis del exceso (05b, 05c, 05d) usan los barrios con al menos 30
    siniestros (columna usar_exceso).

Entradas (datos/procesados/):
    siniestros_preparados.gpkg, barrios.gpkg, estaciones_siata.gpkg,
    lluvia_diaria_estaciones.csv

Salida:
    datos/procesados/barrios_analisis.gpkg
    codigo/05_analisis_por_barrio/barrios_analisis.csv   (misma tabla, sin geometría)

Uso:
    python codigo/05_analisis_por_barrio/05a_tabla_barrios.py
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
sys.path.insert(0, str(RAIZ / "codigo" / "02_lluvia_y_pendiente"))
idw = import_module("02c_lluvia_siniestros_idw").idw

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
    dias_lluviosos = np.zeros(len(barrios))
    n_dias = 0
    for fecha, d in lluvia.groupby("fecha"):
        e = estaciones.loc[d["codigo"]]
        valores, _ = idw(np.column_stack([e.geometry.x, e.geometry.y]),
                         d["lluvia_mm"].to_numpy(), xy)
        suma_mm += valores
        dias_lluviosos += valores > 1.0
        n_dias += 1
    barrios["lluvia_anual_mm"] = (suma_mm / n_dias * 365.25).round(0)
    barrios["pct_dias_lluviosos"] = (dias_lluviosos / n_dias * 100).round(2)

    # ---------------------------------------------- conteos por barrio ---
    cod = "cod_barrio_cat"
    t = pd.DataFrame(index=barrios[cod])
    t["n_victimas"] = v.groupby(cod).size().reindex(t.index, fill_value=0)
    t["n_muertos"] = v[v["gravedad"] == "MUERTO"].groupby(cod).size().reindex(t.index, fill_value=0)
    t["n_lluvioso"] = v.groupby(cod)["dia_lluvioso"].sum().reindex(t.index, fill_value=0)

    barrios = barrios.merge(t, left_on=cod, right_index=True, how="left")
    barrios["pct_siniestros_lluvioso"] = (barrios["n_lluvioso"] / barrios["n_victimas"] * 100).round(2)
    barrios["exceso_pp"] = (barrios["pct_siniestros_lluvioso"] - barrios["pct_dias_lluviosos"]).round(2)
    barrios["usar_exceso"] = (barrios["n_victimas"] >= 30).astype(int)
    anios = 3
    barrios["densidad"] = (barrios["n_victimas"] / barrios["area_km2"] / anios).round(2)
    barrios["log_densidad"] = np.log1p(barrios["densidad"]).round(4)

    columnas = ["cod_barrio_cat", "barrio_cat", "cod_comuna_cat", "comuna_cat", "area_km2",
                "n_victimas", "n_muertos", "densidad", "log_densidad", "pendiente_media_pct",
                "terreno_barrio", "elevacion_media_m", "lluvia_anual_mm", "n_lluvioso",
                "pct_siniestros_lluvioso", "pct_dias_lluviosos", "exceso_pp", "usar_exceso",
                "geometry"]
    barrios = barrios[columnas]
    barrios.to_file(CARPETA / "barrios_analisis.gpkg", driver="GPKG")
    barrios.drop(columns="geometry").to_csv(AQUI / "barrios_analisis.csv", index=False)

    # ---------------------------------------------------------- resumen ---
    u = barrios[barrios["usar_exceso"] == 1]
    print(f"Barrios urbanos: {len(barrios)}; siniestros con víctimas: {len(v):,}")
    print(barrios[["n_victimas", "densidad", "pendiente_media_pct", "lluvia_anual_mm",
                   "pct_dias_lluviosos"]].describe().round(2).to_string())
    print(f"\nBarrios con >= 30 siniestros (se usan para el exceso): {len(u)}")
    print(u["exceso_pp"].describe().round(2).to_string())
    print(f"Barrios con exceso > 0: {(u['exceso_pp'] > 0).sum()} de {len(u)}")
    print(f"Correlación pendiente - exceso: {u[['pendiente_media_pct', 'exceso_pp']].corr().iloc[0, 1]:.3f}")
    print(f"Correlación pendiente - log densidad: {barrios[['pendiente_media_pct', 'log_densidad']].corr().iloc[0, 1]:.3f}")
