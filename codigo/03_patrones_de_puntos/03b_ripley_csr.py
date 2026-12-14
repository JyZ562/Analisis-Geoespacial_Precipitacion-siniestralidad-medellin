"""
Paso 3b - ¿Los siniestros son aleatorios? Vecino más cercano y función K de Ripley.

Tema del curso: Patrones de puntos -> CSR, vecino más cercano, funciones de Ripley.

Hipótesis nula (CSR, Complete Spatial Randomness): los siniestros caen al azar
y de forma uniforme en el área urbana. Si se rechaza, hay agrupamiento.

1. Índice del vecino más cercano (Clark-Evans):
       R = distancia media observada al vecino más cercano
           / distancia esperada bajo CSR = 0,5 * raíz(A / n)
   R < 1 agrupado, R = 1 aleatorio, R > 1 disperso.

2. Función K de Ripley y su versión L:
       K(d) = A / n² * (número de pares de puntos a menos de d)
       L(d) = raíz(K(d) / pi)        bajo CSR, L(d) = d
   Se grafica L(d) - d: si está por encima de la banda de CSR hay
   agrupamiento a la distancia d.

   La banda (envolvente) sale de 99 simulaciones de puntos al azar dentro del
   mismo polígono urbano. Como las simulaciones tienen el mismo borde que los
   datos, no hace falta corrección de borde para la prueba.

   Con 64.000 puntos el conteo de pares es muy pesado, así que se usa una
   muestra aleatoria de 3.000 siniestros por grupo (días secos y lluviosos).

Entradas (datos/procesados/):
    siniestros_preparados.gpkg, area_urbana.gpkg (paso 3a)

Salidas (codigo/03_patrones_de_puntos/):
    figuras/ripley_L.png
    ripley_L.csv

Uso:
    python codigo/03_patrones_de_puntos/03b_ripley_csr.py
"""

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from shapely import contains_xy

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
FIGURA = AQUI / "figuras" / "ripley_L.png"
FIGURA.parent.mkdir(exist_ok=True)

N_MUESTRA = 3000
N_SIMULACIONES = 99
DISTANCIAS = np.arange(50, 3001, 50)      # m
rng = np.random.default_rng(2026)         # semilla fija: resultados reproducibles

TINTA, TINTA_SUAVE = "#1f1f1f", "#5c5c5c"
COLOR_SECO, COLOR_LLUVIOSO = "#2370cd", "#c2410c"


def funcion_L(xy, area_m2, distancias=DISTANCIAS):
    """L(d) = raíz(K(d)/pi), con K(d) = A/n² * pares a menos de d (sin corrección de borde)."""
    n = len(xy)
    arbol = cKDTree(xy)
    pares = arbol.count_neighbors(arbol, distancias) - n      # quita cada punto consigo mismo
    k = area_m2 / n**2 * pares
    return np.sqrt(k / np.pi)


def puntos_csr(poligono, n):
    """n puntos uniformes dentro del polígono (muestreo por rechazo)."""
    xmin, ymin, xmax, ymax = poligono.bounds
    puntos = np.empty((0, 2))
    while len(puntos) < n:
        cand = rng.uniform([xmin, ymin], [xmax, ymax], size=(n * 2, 2))
        cand = cand[contains_xy(poligono, cand[:, 0], cand[:, 1])]
        puntos = np.vstack([puntos, cand])
    return puntos[:n]


def clark_evans(xy, area_m2):
    dist, _ = cKDTree(xy).query(xy, k=2)
    observada = dist[:, 1].mean()
    esperada = 0.5 * np.sqrt(area_m2 / len(xy))
    return observada, esperada, observada / esperada


if __name__ == "__main__":
    s = gpd.read_file(CARPETA / "siniestros_preparados.gpkg")
    s = s[(s["tipo"] == "urbano") & (s["con_victimas"] == 1)]      # base de análisis
    area = gpd.read_file(CARPETA / "area_urbana.gpkg").geometry.iloc[0]
    A = area.area
    print(f"Área urbana: {A / 1e6:.1f} km²")

    # 1. Clark-Evans con todos los siniestros urbanos
    xy_todos = np.column_stack([s.geometry.x, s.geometry.y])
    obs, esp, R = clark_evans(xy_todos, A)
    repetidos = len(xy_todos) - len(np.unique(xy_todos.round(1), axis=0))
    print(f"Vecino más cercano: observado {obs:.1f} m, esperado CSR {esp:.1f} m, R = {R:.3f}")
    print(f"Siniestros con la misma coordenada que otro: {repetidos:,} "
          f"({repetidos / len(xy_todos):.1%}) -> misma intersección o dirección")

    # 2. Función L para días secos y lluviosos (muestra de 3.000)
    resultados = {"d_m": DISTANCIAS}
    for nombre, valor in [("seco", 0), ("lluvioso", 1)]:
        g = s[s["dia_lluvioso"] == valor]
        idx = rng.choice(len(g), N_MUESTRA, replace=False)
        xy = np.column_stack([g.geometry.x.to_numpy()[idx], g.geometry.y.to_numpy()[idx]])
        resultados[f"L_menos_d_{nombre}"] = funcion_L(xy, A) - DISTANCIAS

    sims = np.array([funcion_L(puntos_csr(area, N_MUESTRA), A) - DISTANCIAS
                     for _ in range(N_SIMULACIONES)])
    resultados["csr_min"] = sims.min(axis=0)
    resultados["csr_max"] = sims.max(axis=0)
    tabla = pd.DataFrame(resultados).round(1)
    tabla.to_csv(AQUI / "ripley_L.csv", index=False)

    # ---------------------------------------------------------- figura ---
    fig, ax = plt.subplots(figsize=(9, 5.6), facecolor="white")
    fig.subplots_adjust(left=0.1, right=0.97, top=0.80, bottom=0.13)
    ax.fill_between(DISTANCIAS, tabla["csr_min"], tabla["csr_max"], color="#d9d9d9",
                    label=f"Banda CSR ({N_SIMULACIONES} simulaciones al azar)", linewidth=0)
    ax.plot(DISTANCIAS, tabla["L_menos_d_seco"], color=COLOR_SECO, lw=2, label="Días secos")
    ax.plot(DISTANCIAS, tabla["L_menos_d_lluvioso"], color=COLOR_LLUVIOSO, lw=2,
            label="Días lluviosos (> 1 mm)")
    ax.axhline(0, color=TINTA_SUAVE, lw=0.8)
    ax.set_xlabel("Distancia d (m)", color=TINTA_SUAVE)
    ax.set_ylabel("L(d) − d  (m)", color=TINTA_SUAVE)
    ax.set_xlim(0, DISTANCIAS.max()); ax.set_ylim(bottom=min(0, tabla["csr_min"].min()) - 20)
    ax.grid(axis="y", color="#ececec", lw=0.8); ax.set_axisbelow(True)
    for lado in ["top", "right"]:
        ax.spines[lado].set_visible(False)
    for lado in ["left", "bottom"]:
        ax.spines[lado].set_color("#bdbdbd")
    ax.tick_params(colors=TINTA_SUAVE, length=0)
    ax.legend(frameon=False, loc="lower left", fontsize=9.5, labelcolor=TINTA)
    fig.suptitle("Función L de Ripley: los siniestros están agrupados a todas las escalas",
                 x=0.02, ha="left", fontsize=13, color=TINTA, y=0.96)
    fig.text(0.02, 0.85, f"Muestra aleatoria de {N_MUESTRA:,} siniestros urbanos con víctimas por grupo. "
             "Por encima de la banda gris = más agrupado que el azar.\n"
             "La banda baja con d por el efecto de borde (sin corrección).".replace(",", "."),
             fontsize=9, color=TINTA_SUAVE)
    fig.text(0.02, 0.025, f"Índice de vecino más cercano (siniestros urbanos con víctimas): R = {R:.2f} "
             f"(observado {obs:.0f} m vs. {esp:.0f} m esperado bajo CSR).",
             fontsize=8.5, color=TINTA_SUAVE)
    fig.savefig(FIGURA, dpi=160)

    # ---------------------------------------------------------- resumen ---
    for nombre in ["seco", "lluvioso"]:
        col = tabla[f"L_menos_d_{nombre}"]
        fuera = (col > tabla["csr_max"]).mean()
        print(f"L(d)-d días {nombre:<9}: máximo {col.max():.0f} m a d = "
              f"{DISTANCIAS[col.argmax()]} m; por encima de la banda CSR en el {fuera:.0%} de las distancias")
    print(f"Banda CSR: de {tabla['csr_min'].min():.0f} a {tabla['csr_max'].max():.0f} m")
