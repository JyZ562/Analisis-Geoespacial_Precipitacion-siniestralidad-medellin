"""
Paso 5b - Autocorrelación espacial: I de Moran global y LISA.

Tema del curso: Asociación espacial -> I de Moran (global) y LISA (local).

Se analizan dos variables por barrio (paso 5a):
    log_densidad   log(1 + siniestros con víctimas por km² por año)
    exceso_pp      exceso con lluvia: % de siniestros en día lluvioso menos
                   % de días lluviosos (solo barrios con >= 30 siniestros; los
                   demás quedan en gris "sin datos" y W se arma solo con ellos)

I de Moran global:
    I > 0  barrios parecidos están juntos (agrupamiento)
    I = 0  patrón aleatorio
    I < 0  barrios distintos están juntos (tablero de ajedrez)
    El p-valor se obtiene con 999 permutaciones: se reordenan los valores al
    azar entre los barrios y se ve qué tan raro es el I observado.

LISA (Local Indicators of Spatial Association, Anselin 1995):
    un I de Moran para cada barrio. Clasifica los barrios significativos
    (p < 0,05) en:
        Alto-Alto (AA)  valor alto rodeado de valores altos   (punto caliente)
        Bajo-Bajo (BB)  valor bajo rodeado de valores bajos   (punto frío)
        Alto-Bajo (AB)  valor alto rodeado de bajos           (atípico)
        Bajo-Alto (BA)  valor bajo rodeado de altos           (atípico)

Entradas: datos/procesados/barrios_analisis.gpkg
Salidas:
    codigo/05_analisis_por_barrio/moran_global.csv
    codigo/05_analisis_por_barrio/figuras/moran_dispersion.png
    codigo/05_analisis_por_barrio/figuras/lisa_mapas.png
    datos/procesados/barrios_analisis.gpkg   (se agregan las columnas lisa_*)

Uso:
    pip install libpysal esda
    python codigo/05_analisis_por_barrio/05b_moran_lisa.py
"""

import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from esda.moran import Moran, Moran_Local
from matplotlib.patches import Patch

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
(AQUI / "figuras").mkdir(exist_ok=True)
sys.path.insert(0, str(AQUI))
from pesos import matriz_w  # noqa: E402

TINTA, TINTA_SUAVE = "#1f1f1f", "#5c5c5c"
VARIABLES = {
    "log_densidad": "Densidad de siniestros con víctimas\n(log, por km² y año)",
    "exceso_pp": "Exceso de siniestros en días lluviosos\n(puntos porcentuales; barrios con ≥ 30 siniestros)",
}
CLASES = {1: "Alto-Alto", 2: "Bajo-Alto", 3: "Bajo-Bajo", 4: "Alto-Bajo"}   # cuadrantes de esda
COLORES = {"Alto-Alto": "#b8261c", "Bajo-Bajo": "#1757ac", "Alto-Bajo": "#f2827a",
           "Bajo-Alto": "#84b9f3", "No significativo": "#eeeeee", "Sin datos": "#ffffff"}
np.random.seed(2026)

if __name__ == "__main__":
    b = gpd.read_file(CARPETA / "barrios_analisis.gpkg")
    print(f"Barrios: {len(b)}; con >= 30 siniestros: {b['usar_exceso'].sum()}")

    filas = []
    fig_d, ejes_d = plt.subplots(1, 2, figsize=(12, 5.2), facecolor="white")
    fig_d.subplots_adjust(left=0.07, right=0.98, top=0.8, bottom=0.19, wspace=0.25)
    for (var, titulo), ax in zip(VARIABLES.items(), ejes_d):
        usar = (b["usar_exceso"] == 1) if var == "exceso_pp" else (b["n_victimas"] >= 0)
        sub = b[usar].reset_index()
        w = matriz_w(sub)                                    # W de los barrios que se usan
        y = sub[var].to_numpy()
        mg = Moran(y, w, permutations=999)
        ml = Moran_Local(y, w, permutations=999, seed=2026)
        clase_sub = np.where(ml.p_sim < 0.05, pd.Series(ml.q).map(CLASES), "No significativo")
        b[f"lisa_{var}"] = "Sin datos"
        b.loc[sub["index"], f"lisa_{var}"] = clase_sub
        clase = clase_sub
        print(f"{var}: {w.n} barrios, vecinos promedio {w.mean_neighbors:.1f}")
        filas.append({"variable": var, "I_Moran": round(mg.I, 4), "E_I": round(mg.EI, 4),
                      "z": round(mg.z_sim, 2), "p_perm": mg.p_sim,
                      **{c: int((b[f"lisa_{var}"] == c).sum()) for c in COLORES}})

        # diagrama de dispersión de Moran: valor estandarizado vs rezago espacial
        z = (y - y.mean()) / y.std()
        lag = w.sparse @ z
        col = pd.Series(clase).map(COLORES).to_numpy()
        ax.scatter(z, lag, s=16, c=col, edgecolor="#9e9e9e", linewidth=0.3)
        m, c0 = np.polyfit(z, lag, 1)
        xs = np.linspace(z.min(), z.max(), 10)
        ax.plot(xs, m * xs + c0, color=TINTA, lw=1.2)
        ax.axhline(0, color="#bdbdbd", lw=0.8); ax.axvline(0, color="#bdbdbd", lw=0.8)
        ax.set_xlabel("Valor del barrio (estandarizado)", color=TINTA_SUAVE)
        ax.set_ylabel("Promedio de los vecinos (rezago W·z)", color=TINTA_SUAVE)
        ax.set_title(f"{titulo.split(chr(10))[0]}\nI de Moran = {mg.I:.3f} (p = {mg.p_sim:.3f})"
                     .replace(".", ","), loc="left", fontsize=10, color=TINTA)
        for lado in ["top", "right"]:
            ax.spines[lado].set_visible(False)
        ax.tick_params(colors=TINTA_SUAVE, length=0)
    fig_d.suptitle("Diagramas de dispersión de Moran (pendiente de la recta = I de Moran)",
                   x=0.02, ha="left", fontsize=13, color=TINTA, y=0.97)
    fig_d.legend(handles=[Patch(color=COLORES[k], label=k) for k in COLORES if k != "Sin datos"], ncol=5,
                 loc="lower center", frameon=False, fontsize=9, bbox_to_anchor=(0.5, 0.0))
    fig_d.savefig(AQUI / "figuras" / "moran_dispersion.png", dpi=160)

    # ----------------------------------------------------- mapas LISA ---
    fig, ejes = plt.subplots(1, 2, figsize=(12, 7), facecolor="white")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.83, bottom=0.08, wspace=0.03)
    for (var, titulo), ax in zip(VARIABLES.items(), ejes):
        b.plot(ax=ax, color=b[f"lisa_{var}"].map(COLORES), edgecolor="white", linewidth=0.35)
        b.dissolve().boundary.plot(ax=ax, color="#9e9e9e", linewidth=0.7)
        ax.set_title(titulo, loc="left", fontsize=10.5, color=TINTA)
        ax.set_axis_off()
    fig.legend(handles=[Patch(facecolor=COLORES[k], edgecolor="#bdbdbd", label=k) for k in COLORES], ncol=6,
               loc="lower center", frameon=False, fontsize=9.5, bbox_to_anchor=(0.5, 0.01))
    fig.suptitle("Clusters LISA por barrio (p < 0,05, 999 permutaciones)",
                 x=0.02, ha="left", fontsize=13, color=TINTA, y=0.97)
    fig.savefig(AQUI / "figuras" / "lisa_mapas.png", dpi=160)

    b.to_file(CARPETA / "barrios_analisis.gpkg", driver="GPKG")
    tabla = pd.DataFrame(filas)
    tabla.to_csv(AQUI / "moran_global.csv", index=False)

    # ---------------------------------------------------------- resumen ---
    print(tabla.to_string(index=False))
    for var in VARIABLES:
        for c in ["Alto-Alto", "Bajo-Bajo"]:
            sel = b[b[f"lisa_{var}"] == c]
            comunas = sel["comuna_cat"].value_counts().head(4).to_dict()
            print(f"{var} {c}: {len(sel)} barrios, pendiente media {sel['pendiente_media_pct'].mean():.1f} %; "
                  f"comunas {comunas}")
