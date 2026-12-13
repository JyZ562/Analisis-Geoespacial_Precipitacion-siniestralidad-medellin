"""
Paso 3a - Regresión logística: ¿la lluvia y la pendiente cambian la gravedad?

Tema del curso: Modelos lineales generalizados -> regresión logística.

IMPORTANTE - cómo cambia la base entre años:
    Los siniestros de "SOLO DAÑOS" solo están completos en 2022 (13.066).
    En 2023 hay 85 y en 2024 ninguno: desde 2023 la base solo trae
    siniestros con víctimas. Además, 2022 fue mucho más lluvioso (60 % de
    días con lluvia, contra 40-44 % en 2023 y 2024). Si se mezclan los años,
    "llueve" y "hay solo daños" aparecen juntos solo porque los dos son de
    2022. Por eso se hacen dos modelos, cada uno con los datos donde la
    comparación es válida:

    Modelo A - ¿Hay víctimas?   (2022, solo choques)
        grave = 1 si hubo heridos o muertos, 0 si fue solo de daños.
        Se usa solo 2022 porque es el único año con "solo daños", y solo
        choques porque los atropellos y caídas de ocupante siempre tienen
        víctimas por definición (no hay ningún "solo daños" en esas clases).

    Modelo B - ¿Hay muertos?    (2022-2024, siniestros con víctimas)
        muerto = 1 si hubo muertos, 0 si solo heridos.
        Esta comparación sí es igual en los tres años.

Modelo logístico:
    log( p / (1 - p) ) = b0 + b1*lluvia + b2*terreno + b3*lluvia*terreno + controles
    exp(b) = odds ratio (OR). OR > 1 aumenta la gravedad, OR < 1 la disminuye.

Variables:
    dia_lluvioso    1 si llovió > 1 mm ese día en el punto (paso 1c)
    terreno         tipo de terreno INVÍAS (paso 1g); Escarpado se une a
                    Montañoso (solo 75 siniestros). Referencia: Plano.
    lluvia x terreno  ¿el efecto de la lluvia cambia según el terreno?
    noche           1 entre las 19:00 y las 05:59
    fin_de_semana   1 sábado o domingo
    registro_incompleto  1 si el registro no trae las condiciones de la vía
                    (diseño "Lote o Predio")
    clase (solo B)  tipo de siniestro; referencia: Choque
    anio (solo B)   2022, 2023, 2024

Errores estándar agrupados por barrio (cluster-robust): los siniestros de un
mismo barrio no son independientes (paso 2), y así los p-valores no salen
demasiado optimistas.

Para cada modelo se ajustan dos versiones:
    con lluvia (sí/no) y terreno (categorías)          -> A1, B1
    con lluvia en mm y pendiente en % (continuas)      -> A2, B2

Entradas:
    datos/procesados/siniestros_preparados.gpkg

Salidas (codigo/03_regresion_logistica/):
    odds_ratios.csv               OR, IC 95 % y p-valor
    resumen_modelos.csv           n, eventos, AIC, pseudo R²
    probabilidades_predichas.csv  probabilidad predicha por terreno y lluvia
    figuras/odds_ratios.png
    figuras/probabilidad_predicha.png

Uso:
    pip install statsmodels
    python codigo/03_regresion_logistica/03a_logistica_gravedad.py
"""

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from matplotlib.ticker import NullFormatter

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
(AQUI / "figuras").mkdir(exist_ok=True)

TINTA, TINTA_SUAVE = "#1f1f1f", "#5c5c5c"
COLOR_SECO, COLOR_LLUVIOSO = "#2370cd", "#c2410c"
TERRENOS = ["Plano", "Ondulado", "Montañoso"]
TERRENO = "C(terreno3, Treatment('Plano'))"

FORMULAS = {
    "A1": f"grave ~ dia_lluvioso * {TERRENO} + noche + fin_de_semana + registro_incompleto",
    "A2": "grave ~ log_lluvia * pendiente_10 + noche + fin_de_semana + registro_incompleto",
    "B1": f"muerto ~ dia_lluvioso * {TERRENO} + C(clase, Treatment('Choque')) + noche "
          "+ fin_de_semana + C(anio) + registro_incompleto",
    "B2": "muerto ~ log_lluvia * pendiente_10 + C(clase, Treatment('Choque')) + noche "
          "+ fin_de_semana + C(anio) + registro_incompleto",
}
TITULOS = {"A": "A. ¿Hay víctimas? (2022, choques)",
           "B": "B. ¿Hay muertos? (2022–2024, con víctimas)"}

NOMBRES = {
    "dia_lluvioso": "Día lluvioso (> 1 mm)",
    f"{TERRENO}[T.Ondulado]": "Terreno ondulado",
    f"{TERRENO}[T.Montañoso]": "Terreno montañoso",
    f"dia_lluvioso:{TERRENO}[T.Ondulado]": "Lluvia × ondulado",
    f"dia_lluvioso:{TERRENO}[T.Montañoso]": "Lluvia × montañoso",
    "noche": "Noche (19:00–05:59)",
    "fin_de_semana": "Fin de semana",
    "registro_incompleto": "Registro sin condiciones de vía",
    "C(clase, Treatment('Choque'))[T.Atropello]": "Atropello (vs. choque)",
    "C(clase, Treatment('Choque'))[T.Caida Ocupante]": "Caída de ocupante (vs. choque)",
    "C(clase, Treatment('Choque'))[T.Otro]": "Otro tipo (vs. choque)",
    "C(clase, Treatment('Choque'))[T.Volcamiento]": "Volcamiento (vs. choque)",
    "C(anio)[T.2023]": "Año 2023",
    "C(anio)[T.2024]": "Año 2024",
    "log_lluvia": "log(1 + lluvia mm)",
    "pendiente_10": "Pendiente (+10 %)",
    "log_lluvia:pendiente_10": "log(1 + lluvia) × pendiente",
}
CLAVE = ["Día lluvioso (> 1 mm)", "Terreno ondulado", "Terreno montañoso",
         "Lluvia × ondulado", "Lluvia × montañoso", "Noche (19:00–05:59)", "Fin de semana"]


def preparar(s):
    s = s[s["clase"] != "Incendio"].copy()                       # 9 casos
    s["terreno3"] = s["terreno"].replace({"Escarpado": "Montañoso"})
    hora = pd.to_numeric(s["hora"].str[:2], errors="coerce")
    s["noche"] = ((hora >= 19) | (hora < 6)).astype(int)
    s["fin_de_semana"] = (pd.to_datetime(s["fecha"]).dt.dayofweek >= 5).astype(int)
    s["registro_incompleto"] = (s["diseno_via"] == "Lote o Predio").astype(int)
    s["muerto"] = (s["gravedad"] == "MUERTO").astype(int)
    s["log_lluvia"] = np.log1p(s["lluvia_mm"])
    s["pendiente_10"] = s["pendiente_pct"] / 10
    datos_a = s[(s["anio"] == 2022) & (s["clase"] == "Choque")]
    datos_b = s[s["con_victimas"] == 1]                          # base de análisis
    return datos_a, datos_b


def ajustar(formula, datos):
    """Logit con errores estándar agrupados por barrio."""
    modelo = smf.logit(formula, data=datos)
    grupos = pd.factorize(datos.loc[modelo.data.row_labels, "cod_barrio_cat"])[0]
    return modelo.fit(disp=False, maxiter=200, cov_type="cluster", cov_kwds={"groups": grupos})


def tabla_or(nombre, res):
    ic = np.exp(res.conf_int())
    t = pd.DataFrame({"modelo": nombre, "variable": res.params.index,
                      "OR": np.exp(res.params), "IC95_inf": ic[0], "IC95_sup": ic[1],
                      "p_valor": res.pvalues})
    t = t[t["variable"] != "Intercept"]
    t["variable"] = t["variable"].map(NOMBRES).fillna(t["variable"])
    return t.reset_index(drop=True)


def prob_predicha(res, datos, nombre):
    """Probabilidad media si todos los siniestros tuvieran ese terreno y esa
    lluvia, conservando sus demás características."""
    filas = []
    for terreno in TERRENOS:
        for lluvia in [0, 1]:
            d = datos.assign(terreno3=terreno, dia_lluvioso=lluvia)
            filas.append({"modelo": nombre, "terreno": terreno, "dia_lluvioso": lluvia,
                          "prob_pct": res.predict(d).mean() * 100})
    return pd.DataFrame(filas)


def estilo(ax):
    for lado in ["top", "right"]:
        ax.spines[lado].set_visible(False)
    for lado in ["left", "bottom"]:
        ax.spines[lado].set_color("#bdbdbd")
    ax.tick_params(colors=TINTA_SUAVE, length=0)


if __name__ == "__main__":
    datos_a, datos_b = preparar(gpd.read_file(CARPETA / "siniestros_preparados.gpkg"))
    datos = {"A": datos_a, "B": datos_b}

    res, tablas, resumen, probs = {}, [], [], []
    for nombre, formula in FORMULAS.items():
        d = datos[nombre[0]]
        r = ajustar(formula, d)
        res[nombre] = r
        tablas.append(tabla_or(nombre, r))
        y = r.model.endog
        resumen.append({"modelo": nombre, "n": int(r.nobs), "eventos": int(y.sum()),
                        "pct_eventos": round(y.mean() * 100, 2), "AIC": round(r.aic, 1),
                        "pseudo_R2_McFadden": round(r.prsquared, 4),
                        "convergio": bool(r.mle_retvals["converged"])})
        if nombre.endswith("1"):
            probs.append(prob_predicha(r, d, nombre))

    ors = pd.concat(tablas)
    ors.round(4).to_csv(AQUI / "odds_ratios.csv", index=False)
    resumen = pd.DataFrame(resumen)
    resumen.to_csv(AQUI / "resumen_modelos.csv", index=False)
    probs = pd.concat(probs)
    probs.round(3).to_csv(AQUI / "probabilidades_predichas.csv", index=False)

    # -------------------------------------------- figura 1: odds ratios ---
    fig, ejes = plt.subplots(1, 2, figsize=(13, 5.6), facecolor="white", sharey=True)
    fig.subplots_adjust(left=0.2, right=0.98, top=0.8, bottom=0.13, wspace=0.08)
    for ax, nombre in zip(ejes, ["A1", "B1"]):
        t = ors[(ors["modelo"] == nombre) & ors["variable"].isin(CLAVE)]
        t = t.set_index("variable").reindex(CLAVE[::-1])
        y = np.arange(len(t))
        sig = t["p_valor"] < 0.05
        colores = np.where(sig, "#c2410c", "#9e9e9e")
        ax.hlines(y, t["IC95_inf"], t["IC95_sup"], color=colores, lw=2)
        ax.scatter(t["OR"], y, color=colores, s=36, zorder=3)
        ax.axvline(1, color=TINTA_SUAVE, lw=0.8)
        ax.set_xscale("log")
        ticks = [0.25, 0.5, 1, 2, 4]
        ax.set_xticks(ticks); ax.set_xticklabels([str(v).replace(".", ",") for v in ticks])
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(0.2, 5)
        ax.set_yticks(y); ax.set_yticklabels(t.index, fontsize=9.5, color=TINTA)
        ax.grid(axis="x", color="#ececec"); ax.set_axisbelow(True)
        estilo(ax); ax.spines["left"].set_visible(False)
        n = resumen.set_index("modelo").loc[nombre]
        miles = lambda v: f"{v:,}".replace(",", ".")
        ax.set_title(f"{TITULOS[nombre[0]]}\nn = {miles(n['n'])}, eventos = {miles(n['eventos'])}",
                     loc="left", fontsize=10.5, color=TINTA)
        ax.set_xlabel("Odds ratio (escala log), IC 95 %", color=TINTA_SUAVE)
    fig.suptitle("Regresión logística de la gravedad: lluvia, terreno y controles",
                 x=0.02, ha="left", fontsize=13, color=TINTA, y=0.97)
    fig.text(0.02, 0.905, "Naranja: significativo (p < 0,05). Gris: no significativo. "
             "Referencia: día seco, terreno plano. Errores agrupados por barrio.",
             fontsize=9, color=TINTA_SUAVE)
    fig.text(0.02, 0.02, "El modelo B también controla tipo de siniestro, año y registro incompleto; "
             "el A, registro incompleto (no se muestran).", fontsize=8.5, color=TINTA_SUAVE)
    fig.savefig(AQUI / "figuras" / "odds_ratios.png", dpi=160)

    # ------------------------------- figura 2: probabilidades predichas ---
    fig, ejes = plt.subplots(1, 2, figsize=(12, 5), facecolor="white")
    fig.subplots_adjust(left=0.07, right=0.98, top=0.78, bottom=0.12, wspace=0.22)
    for ax, nombre, unidad in [(ejes[0], "A1", "% con víctimas"), (ejes[1], "B1", "% con muertos")]:
        p = probs[probs["modelo"] == nombre]
        x = np.arange(len(TERRENOS)); ancho = 0.36
        for k, (ll, color, etiqueta) in enumerate([(0, COLOR_SECO, "Día seco"),
                                                   (1, COLOR_LLUVIOSO, "Día lluvioso")]):
            v = p[p["dia_lluvioso"] == ll].set_index("terreno").loc[TERRENOS, "prob_pct"].to_numpy()
            barras = ax.bar(x + (k - 0.5) * (ancho + 0.02), v, ancho, color=color, label=etiqueta)
            dec = 1 if nombre == "A1" else 2
            for b, val in zip(barras, v):
                ax.text(b.get_x() + b.get_width() / 2, val * 1.01, f"{val:.{dec}f}".replace(".", ","),
                        ha="center", va="bottom", fontsize=9, color=TINTA)
        ax.set_xticks(x); ax.set_xticklabels(TERRENOS, color=TINTA)
        ax.set_ylabel(f"Probabilidad predicha ({unidad})", color=TINTA_SUAVE)
        ax.set_title(TITULOS[nombre[0]], loc="left", fontsize=10.5, color=TINTA)
        ax.set_ylim(0, p["prob_pct"].max() * 1.18)
        ax.grid(axis="y", color="#ececec"); ax.set_axisbelow(True)
        estilo(ax)
    ejes[0].legend(frameon=False, loc="upper left", fontsize=9.5, labelcolor=TINTA, ncol=2)
    fig.suptitle("Probabilidad predicha según terreno y lluvia (modelos A1 y B1)",
                 x=0.02, ha="left", fontsize=13, color=TINTA, y=0.97)
    fig.text(0.02, 0.88, "Promedio de las predicciones si todos los siniestros tuvieran ese terreno "
             "y esa lluvia, con sus demás características.", fontsize=9, color=TINTA_SUAVE)
    muertes_mont = int(datos_b.loc[datos_b["terreno3"] == "Montañoso", "muerto"].sum())
    fig.text(0.98, 0.015, f"B, montañoso: solo {muertes_mont} muertes; la diferencia seco/lluvioso "
             "no es significativa (interacción p = 0,10).", ha="right", fontsize=8.5, color=TINTA_SUAVE)
    fig.savefig(AQUI / "figuras" / "probabilidad_predicha.png", dpi=160)

    # ---------------------------------------------------------- resumen ---
    pd.set_option("display.width", 160)
    print(resumen.to_string(index=False))
    for nombre in FORMULAS:
        t = ors[ors["modelo"] == nombre]
        print(f"\n{nombre}:")
        print(t[["variable", "OR", "IC95_inf", "IC95_sup", "p_valor"]].round(3).to_string(index=False))
    print("\nProbabilidad predicha (%):")
    print(probs.pivot_table(index=["modelo", "terreno"], columns="dia_lluvioso",
                            values="prob_pct").round(2).to_string())
