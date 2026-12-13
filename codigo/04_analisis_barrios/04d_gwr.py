"""
Paso 4d - Regresión geográficamente ponderada (GWR).

Tema del curso: modelos para heterogeneidad espacial -> GWR.

Idea:
    OLS, SAR y SEM dan UN coeficiente para toda la ciudad. La GWR ajusta una
    regresión distinta en cada barrio usando solo los barrios cercanos,
    ponderados por distancia (kernel bisquare). Así se obtiene un mapa del
    coeficiente: dónde la pendiente pesa más y dónde menos.

        y_i = b0(u_i, v_i) + b1(u_i, v_i) * pendiente_i + b2(u_i, v_i) * lluvia_i + e_i

    Ancho de banda ADAPTATIVO: en vez de una distancia fija se usa un número
    de vecinos (barrios); se elige el que minimiza el AICc (mgwr.sel_bw).
    Las variables se estandarizan (media 0, desviación 1) para que los
    coeficientes sean comparables.

    Un coeficiente local solo se pinta si es significativo, usando la
    corrección de pruebas múltiples de da Silva y Fotheringham (2016),
    que trae mgwr (filter_tvals).

Se ajusta para las dos respuestas del paso 4c:
    log_densidad  densidad de siniestros con víctimas
    z_lluvia      sensibilidad a la lluvia

Entradas: datos/procesados/barrios_analisis.gpkg
Salidas:
    codigo/04_analisis_barrios/gwr_resumen.csv
    codigo/04_analisis_barrios/figuras/gwr_pendiente.png
    datos/procesados/barrios_analisis.gpkg  (se agregan los coeficientes locales gwr_*)

Uso:
    pip install mgwr
    python codigo/04_analisis_barrios/04d_gwr.py
"""

import warnings
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from mgwr.gwr import GWR
from mgwr.sel_bw import Sel_BW

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
(AQUI / "figuras").mkdir(exist_ok=True)
warnings.filterwarnings("ignore")

TINTA, TINTA_SUAVE = "#1f1f1f", "#5c5c5c"
DIVERGENTE = LinearSegmentedColormap.from_list(
    "div", ["#1757ac", "#6aabf1", "#efefef", "#f2827a", "#b8261c"])
X_VARS = ["pendiente_media_pct", "lluvia_anual_mm"]
RESPUESTAS = {"log_densidad": "A. Densidad de siniestros con víctimas",
              "z_lluvia": "B. Sensibilidad a la lluvia"}


def estandarizar(a):
    return (a - a.mean(axis=0)) / a.std(axis=0)


if __name__ == "__main__":
    b = gpd.read_file(CARPETA / "barrios_analisis.gpkg")
    coords = np.column_stack([b.centroid.x, b.centroid.y])
    X = estandarizar(b[X_VARS].to_numpy())
    filas = []

    fig, ejes = plt.subplots(1, 2, figsize=(12, 6.8), facecolor="white")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.8, bottom=0.08, wspace=0.03)
    for (var, titulo), ax in zip(RESPUESTAS.items(), ejes):
        y = estandarizar(b[[var]].to_numpy())
        bw = Sel_BW(coords, y, X, kernel="bisquare", fixed=False).search(criterion="AICc")
        res = GWR(coords, y, X, bw, kernel="bisquare", fixed=False).fit()
        coef_pend = res.params[:, 1]
        filtrado = res.filter_tvals()[:, 1]                 # 0 donde no es significativo
        b[f"gwr_{var}_pendiente"] = coef_pend.round(4)
        b[f"gwr_{var}_pendiente_sig"] = (filtrado != 0).astype(int)
        b[f"gwr_{var}_R2_local"] = res.localR2.flatten().round(4)

        # comparación con el modelo global (OLS con las mismas variables estandarizadas)
        Xc = np.column_stack([np.ones(len(y)), X])
        beta_ols = np.linalg.lstsq(Xc, y, rcond=None)[0].flatten()
        resid = y.flatten() - Xc @ beta_ols
        r2_ols = 1 - (resid ** 2).sum() / ((y - y.mean()) ** 2).sum()
        filas.append({
            "respuesta": var, "ancho_banda_vecinos": int(bw), "R2_GWR": res.R2, "AICc_GWR": res.aicc,
            "R2_OLS": r2_ols, "coef_pendiente_OLS": beta_ols[1],
            "coef_pendiente_GWR_min": coef_pend.min(), "coef_pendiente_GWR_mediana": np.median(coef_pend),
            "coef_pendiente_GWR_max": coef_pend.max(),
            "barrios_pendiente_significativa": int((filtrado != 0).sum()),
            "barrios_pendiente_negativa_sig": int((filtrado < 0).sum()),
            "barrios_pendiente_positiva_sig": int((filtrado > 0).sum()),
        })

        lim = max(abs(coef_pend).max(), 0.1)
        b.plot(ax=ax, color="#f3f3f3", edgecolor="white", linewidth=0.3)
        sig = b[filtrado != 0]
        sig.plot(ax=ax, column=f"gwr_{var}_pendiente", cmap=DIVERGENTE,
                 norm=TwoSlopeNorm(0, -lim, lim), edgecolor="white", linewidth=0.3)
        b.dissolve().boundary.plot(ax=ax, color="#9e9e9e", linewidth=0.7)
        coma = lambda v: f"{v:.2f}".replace(".", ",")
        ax.set_title(f"{titulo}\nancho de banda = {int(bw)} barrios vecinos, R² GWR = "
                     f"{coma(res.R2)} (OLS {coma(r2_ols)})",
                     loc="left", fontsize=10.5, color=TINTA)
        ax.set_axis_off()
        sm = plt.cm.ScalarMappable(cmap=DIVERGENTE, norm=TwoSlopeNorm(0, -lim, lim))
        barra = fig.colorbar(sm, ax=ax, orientation="horizontal", shrink=0.7, pad=0.01)
        barra.set_label("Coeficiente local de la pendiente (estandarizado)", color=TINTA_SUAVE, fontsize=9)
        barra.outline.set_visible(False)
        barra.ax.tick_params(labelsize=8, colors=TINTA_SUAVE, length=0)

    fig.suptitle("GWR: efecto local de la pendiente media del barrio",
                 x=0.02, ha="left", fontsize=13, color=TINTA, y=0.97)
    fig.text(0.02, 0.9, "Azul: más pendiente -> menos (densidad o sensibilidad a la lluvia). "
             "Gris: coeficiente no significativo (corrección por pruebas múltiples). "
             "Controla la lluvia anual.", fontsize=9, color=TINTA_SUAVE)
    fig.savefig(AQUI / "figuras" / "gwr_pendiente.png", dpi=160)

    b.to_file(CARPETA / "barrios_analisis.gpkg", driver="GPKG")
    tabla = pd.DataFrame(filas).round(4)
    tabla.to_csv(AQUI / "gwr_resumen.csv", index=False)
    print(tabla.T.to_string())
    for var in RESPUESTAS:
        sig = b[b[f"gwr_{var}_pendiente_sig"] == 1]
        print(f"\n{var}: comunas con efecto significativo de la pendiente:",
              sig["comuna_cat"].value_counts().head(6).to_dict())
