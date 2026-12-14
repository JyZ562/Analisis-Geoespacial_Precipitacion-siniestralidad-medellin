"""
Paso 3c - Puntos críticos de siniestralidad con DBSCAN.

Tema del curso: Patrones de puntos -> clustering (DBSCAN).

Idea:
    DBSCAN agrupa puntos que están densamente juntos y deja como "ruido" los
    aislados. Tiene dos parámetros:
        eps         = 50 m   radio de búsqueda alrededor de cada punto
        min_samples = 100    siniestros mínimos dentro de ese radio para que
                             el punto sea "núcleo" de un cluster
    Con 3 años de datos, 100 siniestros con víctimas en 50 m son unos 33 por año en el
    mismo sitio: es la escala de una intersección o un tramo crítico.

    El 81 % de los siniestros comparte coordenada con otro (misma intersección
    o dirección geocodificada). Para no repetir cálculos, se trabaja con las
    coordenadas únicas y se le da a cada una un peso igual a cuántos siniestros
    tiene (sample_weight). El resultado es el mismo que con todos los puntos.

Luego, para cada punto crítico se calcula:
    - número de siniestros, % en día lluvioso, % con muertos
    - pendiente mediana y tipo de terreno más frecuente
    - barrio y comuna
    y se compara lo que pasa dentro de los puntos críticos con lo de afuera.

Entradas (datos/procesados/):
    siniestros_preparados.gpkg, area_urbana.gpkg, barrios.gpkg

Salidas:
    datos/procesados/puntos_criticos.gpkg      un punto por cluster (centroide) con sus estadísticas
    codigo/03_patrones_de_puntos/puntos_criticos.csv
    codigo/03_patrones_de_puntos/figuras/dbscan_puntos_criticos.png

Uso:
    pip install scikit-learn
    python codigo/03_patrones_de_puntos/03c_dbscan_puntos_criticos.py
"""

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from sklearn.cluster import DBSCAN

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
FIGURA = AQUI / "figuras" / "dbscan_puntos_criticos.png"
FIGURA.parent.mkdir(exist_ok=True)

EPS = 50          # m
MIN_SAMPLES = 100 # siniestros

TINTA, TINTA_SUAVE = "#1f1f1f", "#5c5c5c"
DIVERGENTE = LinearSegmentedColormap.from_list(
    "div", ["#1757ac", "#6aabf1", "#efefef", "#f2827a", "#b8261c"])


def moda(serie):
    return serie.mode().iloc[0] if len(serie.mode()) else None


if __name__ == "__main__":
    s = gpd.read_file(CARPETA / "siniestros_preparados.gpkg")
    s = s[(s["tipo"] == "urbano") & (s["con_victimas"] == 1)].reset_index(drop=True)   # base de análisis
    s["muerto"] = (s["gravedad"] == "MUERTO").astype(int)
    area = gpd.read_file(CARPETA / "area_urbana.gpkg")
    barrios = gpd.read_file(CARPETA / "barrios.gpkg")

    # coordenadas únicas + peso (cuántos siniestros hay en cada una)
    xy = np.column_stack([s.geometry.x.round(1), s.geometry.y.round(1)])
    unicos, inversa, peso = np.unique(xy, axis=0, return_inverse=True, return_counts=True)

    modelo = DBSCAN(eps=EPS, min_samples=MIN_SAMPLES).fit(unicos, sample_weight=peso)
    s["cluster"] = modelo.labels_[inversa.ravel()]          # -1 = ruido (fuera de clusters)
    s["en_cluster"] = s["cluster"] >= 0

    # ------------------------------------------------ estadísticas por cluster ---
    c = s[s["en_cluster"]]
    tabla = c.groupby("cluster").agg(
        siniestros=("grave", "size"),
        pct_dia_lluvioso=("dia_lluvioso", "mean"),
        pct_con_muertos=("muerto", "mean"),
        muertos=("gravedad", lambda g: (g == "MUERTO").sum()),
        pendiente_mediana=("pendiente_pct", "median"),
        terreno=("terreno", moda),
        barrio=("barrio_cat", moda),
        comuna=("comuna_cat", moda),
        x=("geometry", lambda g: g.x.mean()),
        y=("geometry", lambda g: g.y.mean()),
    )
    tabla[["pct_dia_lluvioso", "pct_con_muertos"]] *= 100
    tabla = tabla.round(1).sort_values("siniestros", ascending=False)
    tabla.insert(0, "ranking", range(1, len(tabla) + 1))
    tabla.to_csv(AQUI / "puntos_criticos.csv")
    criticos = gpd.GeoDataFrame(tabla.drop(columns=["x", "y"]),
                                geometry=gpd.points_from_xy(tabla["x"], tabla["y"]), crs=s.crs)
    criticos.to_file(CARPETA / "puntos_criticos.gpkg", driver="GPKG")

    # ---------------------------------------------------------- figura ---
    promedio_lluvia = s["dia_lluvioso"].mean() * 100
    fig, ax = plt.subplots(figsize=(8.5, 8.6), facecolor="white")
    fig.subplots_adjust(left=0.02, right=0.98, top=0.89, bottom=0.03)
    area.plot(ax=ax, color="#f3f3f3", edgecolor="#9e9e9e", linewidth=0.8)
    barrios[barrios["tipo"] == "urbano"].boundary.plot(ax=ax, color="white", linewidth=0.5)
    ruido = s[~s["en_cluster"]]
    ax.scatter(ruido.geometry.x, ruido.geometry.y, s=0.3, color="#bdbdbd", alpha=0.35,
               rasterized=True)
    lim = max(abs(tabla["pct_dia_lluvioso"] - promedio_lluvia).max(), 1)
    puntos = ax.scatter(tabla["x"], tabla["y"], s=tabla["siniestros"] / 2.2,
                        c=tabla["pct_dia_lluvioso"], cmap=DIVERGENTE,
                        norm=TwoSlopeNorm(promedio_lluvia, promedio_lluvia - lim, promedio_lluvia + lim),
                        edgecolor="white", linewidth=1, zorder=3)
    for k, (_, fila) in enumerate(tabla.head(5).iterrows()):
        # posición de cada etiqueta (derecha/izquierda, arriba/abajo) para que no se encimen
        dx, dy = [(12, 14), (-10, 4), (-12, -10), (-10, 4), (14, -14)][k]
        ax.annotate(f"{int(fila['ranking'])}. {fila['barrio']} ({int(fila['siniestros'])})",
                    (fila["x"], fila["y"]), xytext=(dx, dy),
                    textcoords="offset points", ha="left" if dx > 0 else "right",
                    fontsize=8.5, color=TINTA,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.8))
    ax.set_aspect("equal"); ax.set_axis_off()
    barra = fig.colorbar(puntos, ax=ax, orientation="horizontal", shrink=0.6, pad=0.01)
    barra.set_label(f"% de sus siniestros en día lluvioso (centro gris = promedio urbano, "
                    f"{promedio_lluvia:.1f} %)".replace(".", ","), color=TINTA_SUAVE, fontsize=9)
    barra.outline.set_visible(False)
    barra.ax.tick_params(labelsize=8, colors=TINTA_SUAVE, length=0)
    fig.suptitle(f"{len(tabla)} puntos críticos de siniestralidad (DBSCAN)",
                 x=0.03, ha="left", fontsize=13.5, color=TINTA, y=0.965)
    fig.text(0.03, 0.915, f"eps = {EPS} m, mínimo {MIN_SAMPLES} siniestros con víctimas. Tamaño del círculo = "
             "número de siniestros. Gris claro: siniestros fuera de clusters.",
             fontsize=9, color=TINTA_SUAVE)
    fig.savefig(FIGURA, dpi=160)

    # ---------------------------------------------------------- resumen ---
    print(f"Coordenadas únicas: {len(unicos):,} para {len(s):,} siniestros urbanos")
    print(f"Puntos críticos (clusters): {len(tabla)}")
    print(f"Siniestros dentro de puntos críticos: {s['en_cluster'].sum():,} "
          f"({s['en_cluster'].mean():.1%})")
    comp = s.groupby("en_cluster").agg(pct_lluvioso=("dia_lluvioso", "mean"),
                                       pct_con_muertos=("muerto", "mean"),
                                       pendiente_mediana=("pendiente_pct", "median"))
    comp[["pct_lluvioso", "pct_con_muertos"]] *= 100
    comp.index = comp.index.map({False: "fuera de puntos críticos", True: "en puntos críticos"})
    print("\nComparación:")
    print(comp.round(2).to_string())
    print("\nTerreno de los puntos críticos:", tabla["terreno"].value_counts().to_dict())
    print("\nLos 10 puntos críticos con más siniestros:")
    print(tabla.head(10)[["siniestros", "pct_dia_lluvioso", "pct_con_muertos", "muertos",
                          "pendiente_mediana", "terreno", "barrio", "comuna"]].to_string())
