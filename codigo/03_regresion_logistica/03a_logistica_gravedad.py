"""
Paso 3a - Regresión logística: ¿la lluvia y el terreno cambian la gravedad?

Tema del curso: Modelos lineales generalizados -> regresión logística.

IMPORTANTE - cómo cambia la base entre años:
    Los siniestros de "SOLO DAÑOS" solo están completos en 2022 (ver
    datos/siniestros/depurados/). Por eso hay dos preguntas, cada una con los
    datos donde la comparación es válida:

    Modelo A - ¿El choque tiene víctimas?   (2022, solo choques)
        grave = 1 si hubo heridos o muertos, 0 si fue solo de daños.
        Solo 2022 (único año con "solo daños") y solo choques (los atropellos
        y caídas de ocupante siempre tienen víctimas).

    Modelo B - ¿El siniestro tiene muertos?   (2022-2024, base de análisis)
        muerto = 1 si hubo muertos, 0 si solo heridos.

Modelo logístico:
    log( p / (1 - p) ) = b0 + b1*x1 + b2*x2 + ...
    p = probabilidad del evento (víctimas en A, muertos en B)
    exp(b) = odds ratio (OR). OR > 1 aumenta la probabilidad, OR < 1 la disminuye.

Variables:
    dia_lluvioso    1 si llovió > 1 mm ese día en el punto (paso 1c)
    terreno         tipo de terreno INVÍAS (paso 1g); Escarpado se une a
                    Montañoso (solo 66 siniestros). Referencia: Plano.
    noche           1 entre las 19:00 y las 05:59
    fin_de_semana   1 sábado o domingo
    registro_incompleto  1 si el registro no trae las condiciones de la vía
    clase (solo B)  tipo de siniestro; referencia: Choque
    anio (solo B)   2022, 2023, 2024; referencia: 2024

Dos formas de ver el efecto de la lluvia:
    1. Modelo general: lluvia + terreno + controles, con todos los siniestros.
    2. Un modelo POR TIPO DE TERRENO (plano, ondulado, montañoso): lluvia +
       controles. Se compara el OR de la lluvia entre terrenos para ver si la
       lluvia pesa distinto en lo plano y en lo montañoso.

Probabilidad para un siniestro típico (con la fórmula logística):
    p = 1 / (1 + exp( -(b0 + b_lluvia * lluvia) ))
    con las demás variables en su valor de referencia: choque, de día, entre
    semana, registro completo (y año 2024 en el modelo B). Se calcula con el
    modelo de cada terreno, para día seco (lluvia = 0) y lluvioso (lluvia = 1).

Entradas:
    datos/procesados/siniestros_preparados.gpkg

Salidas (codigo/03_regresion_logistica/):
    odds_ratios.csv               OR, IC 95 % y p-valor de todos los modelos
    or_lluvia.csv                 OR de la lluvia en cada modelo
    resumen_modelos.csv           n, eventos, AIC, pseudo R²
    probabilidades_tipicas.csv    probabilidad para el siniestro típico
    figuras/or_lluvia_por_terreno.png
    figuras/probabilidad_tipica.png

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
for viejo in ["figuras/odds_ratios.png", "figuras/probabilidad_predicha.png",
              "probabilidades_predichas.csv"]:                       # archivos de la versión anterior
    (AQUI / viejo).unlink(missing_ok=True)

TINTA, TINTA_SUAVE = "#1f1f1f", "#5c5c5c"
COLOR_SECO, COLOR_LLUVIOSO = "#2370cd", "#c2410c"
TERRENOS = ["Plano", "Ondulado", "Montañoso"]

CONTROLES_A = "noche + fin_de_semana + registro_incompleto"
CONTROLES_B = ("C(clase, Treatment('Choque')) + noche + fin_de_semana "
               "+ C(anio, Treatment(2024)) + registro_incompleto")
TERRENO = "C(terreno3, Treatment('Plano'))"
PREGUNTAS = {
    "A": ("grave", CONTROLES_A, "A. ¿El choque tiene víctimas? (2022)"),
    "B": ("muerto", CONTROLES_B, "B. ¿El siniestro tiene muertos? (2022–2024)"),
}

NOMBRES = {
    "dia_lluvioso": "Día lluvioso (> 1 mm)",
    f"{TERRENO}[T.Ondulado]": "Terreno ondulado (vs. plano)",
    f"{TERRENO}[T.Montañoso]": "Terreno montañoso (vs. plano)",
    "noche": "Noche (19:00–05:59)",
    "fin_de_semana": "Fin de semana",
    "registro_incompleto": "Registro sin condiciones de vía",
    "C(clase, Treatment('Choque'))[T.Atropello]": "Atropello (vs. choque)",
    "C(clase, Treatment('Choque'))[T.Caida Ocupante]": "Caída de ocupante (vs. choque)",
    "C(clase, Treatment('Choque'))[T.Otro]": "Otro tipo (vs. choque)",
    "C(clase, Treatment('Choque'))[T.Volcamiento]": "Volcamiento (vs. choque)",
    "C(anio, Treatment(2024))[T.2022]": "Año 2022 (vs. 2024)",
    "C(anio, Treatment(2024))[T.2023]": "Año 2023 (vs. 2024)",
}


def preparar(s):
    s = s[s["clase"] != "Incendio"].copy()                       # 9 casos
    s["terreno3"] = s["terreno"].replace({"Escarpado": "Montañoso"})
    hora = pd.to_numeric(s["hora"].str[:2], errors="coerce")
    s["noche"] = ((hora >= 19) | (hora < 6)).astype(int)
    s["fin_de_semana"] = (pd.to_datetime(s["fecha"]).dt.dayofweek >= 5).astype(int)
    s["registro_incompleto"] = (s["diseno_via"] == "Lote o Predio").astype(int)
    s["muerto"] = (s["gravedad"] == "MUERTO").astype(int)
    datos_a = s[(s["anio"] == 2022) & (s["clase"] == "Choque")]
    datos_b = s[s["con_victimas"] == 1]                          # base de análisis
    return {"A": datos_a, "B": datos_b}


def tabla_or(nombre, res):
    ic = np.exp(res.conf_int())
    t = pd.DataFrame({"modelo": nombre, "variable": res.params.index,
                      "OR": np.exp(res.params), "IC95_inf": ic[0], "IC95_sup": ic[1],
                      "p_valor": res.pvalues})
    t = t[t["variable"] != "Intercept"]
    t["variable"] = t["variable"].map(NOMBRES).fillna(t["variable"])
    return t.reset_index(drop=True)


def estilo(ax):
    for lado in ["top", "right"]:
        ax.spines[lado].set_visible(False)
    for lado in ["left", "bottom"]:
        ax.spines[lado].set_color("#bdbdbd")
    ax.tick_params(colors=TINTA_SUAVE, length=0)


if __name__ == "__main__":
    datos = preparar(gpd.read_file(CARPETA / "siniestros_preparados.gpkg"))

    tablas, resumen, probs, or_lluvia = [], [], [], []
    for clave, (y, controles, titulo) in PREGUNTAS.items():
        d = datos[clave]
        modelos = {f"{clave}_general": (f"{y} ~ dia_lluvioso + {TERRENO} + {controles}", d)}
        for terreno in TERRENOS:
            modelos[f"{clave}_{terreno}"] = (f"{y} ~ dia_lluvioso + {controles}",
                                            d[d["terreno3"] == terreno])
        for nombre, (formula, dd) in modelos.items():
            r = smf.logit(formula, data=dd).fit(disp=False, maxiter=200)
            sub = nombre.split("_", 1)[1]
            tablas.append(tabla_or(nombre, r))
            resumen.append({"modelo": nombre, "n": int(r.nobs), "eventos": int(r.model.endog.sum()),
                            "pct_eventos": round(r.model.endog.mean() * 100, 2),
                            "AIC": round(r.aic, 1), "pseudo_R2_McFadden": round(r.prsquared, 4)})
            ic = np.exp(r.conf_int().loc["dia_lluvioso"])
            or_lluvia.append({"pregunta": clave, "modelo": sub,
                              "OR": np.exp(r.params["dia_lluvioso"]), "IC95_inf": ic[0],
                              "IC95_sup": ic[1], "p_valor": r.pvalues["dia_lluvioso"],
                              "n": int(r.nobs), "eventos": int(r.model.endog.sum())})
            if sub in TERRENOS:
                b0, b1 = r.params["Intercept"], r.params["dia_lluvioso"]
                for ll in [0, 1]:
                    probs.append({"pregunta": clave, "terreno": sub, "dia_lluvioso": ll,
                                  "prob_pct": 100 / (1 + np.exp(-(b0 + b1 * ll)))})

    ors = pd.concat(tablas)
    ors.round(4).to_csv(AQUI / "odds_ratios.csv", index=False)
    resumen = pd.DataFrame(resumen)
    resumen.to_csv(AQUI / "resumen_modelos.csv", index=False)
    probs = pd.DataFrame(probs)
    probs.round(3).to_csv(AQUI / "probabilidades_tipicas.csv", index=False)
    or_lluvia = pd.DataFrame(or_lluvia)
    or_lluvia.round(4).to_csv(AQUI / "or_lluvia.csv", index=False)

    # ----------------------------- figura 1: OR de la lluvia por terreno ---
    etiquetas = ["Todos (modelo general)", "Terreno plano", "Terreno ondulado", "Terreno montañoso"]
    fig, ejes = plt.subplots(1, 2, figsize=(12.5, 4.6), facecolor="white", sharey=True)
    fig.subplots_adjust(left=0.17, right=0.98, top=0.75, bottom=0.15, wspace=0.08)
    for ax, clave in zip(ejes, PREGUNTAS):
        t = or_lluvia[or_lluvia["pregunta"] == clave].set_index("modelo").loc[
            ["general"] + TERRENOS].iloc[::-1]
        y = np.arange(len(t))
        colores = np.where(t["p_valor"] < 0.05, "#c2410c", "#9e9e9e")
        ax.hlines(y, t["IC95_inf"], t["IC95_sup"], color=colores, lw=2.2)
        ax.scatter(t["OR"], y, color=colores, s=40, zorder=3)
        for yi, (_, fila) in zip(y, t.iterrows()):
            pv = "p < 0,001" if fila["p_valor"] < 0.001 else f"p = {fila['p_valor']:.3f}".replace(".", ",")
            ax.text(5.2, yi, f"OR {fila['OR']:.2f}".replace(".", ",") + f"  ({pv})",
                    va="center", fontsize=8.5, color=TINTA_SUAVE)      # columna de valores a la derecha
        ax.axvline(1, color=TINTA_SUAVE, lw=0.8)
        ax.set_xscale("log")
        ticks = [0.5, 1, 2, 4]
        ax.set_xticks(ticks); ax.set_xticklabels([str(v).replace(".", ",") for v in ticks])
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(0.4, 16)
        ax.set_yticks(y); ax.set_yticklabels(etiquetas[::-1], fontsize=9.5, color=TINTA)
        ax.grid(axis="x", color="#ececec"); ax.set_axisbelow(True)
        estilo(ax); ax.spines["left"].set_visible(False)
        ax.set_title(PREGUNTAS[clave][2], loc="left", fontsize=10.5, color=TINTA)
        ax.set_xlabel("Odds ratio de la lluvia (escala log), IC 95 %", color=TINTA_SUAVE)
    fig.suptitle("Efecto de la lluvia según el tipo de terreno (un modelo logístico por terreno)",
                 x=0.02, ha="left", fontsize=13, color=TINTA, y=0.97)
    fig.text(0.02, 0.86, "OR < 1: la lluvia baja la probabilidad; OR > 1: la sube. Naranja: p < 0,05. "
             "Cada modelo controla noche, fin de semana y registro incompleto (B también tipo y año).",
             fontsize=9, color=TINTA_SUAVE)
    fig.savefig(AQUI / "figuras" / "or_lluvia_por_terreno.png", dpi=160)

    # -------------------- figura 2: probabilidad para el siniestro típico ---
    fig, ejes = plt.subplots(1, 2, figsize=(12, 5), facecolor="white")
    fig.subplots_adjust(left=0.07, right=0.98, top=0.76, bottom=0.12, wspace=0.22)
    for ax, clave, unidad in [(ejes[0], "A", "% con víctimas"), (ejes[1], "B", "% con muertos")]:
        p = probs[probs["pregunta"] == clave]
        x = np.arange(len(TERRENOS)); ancho = 0.36
        for k, (ll, color, etiqueta) in enumerate([(0, COLOR_SECO, "Día seco"),
                                                   (1, COLOR_LLUVIOSO, "Día lluvioso")]):
            v = p[p["dia_lluvioso"] == ll].set_index("terreno").loc[TERRENOS, "prob_pct"].to_numpy()
            barras = ax.bar(x + (k - 0.5) * (ancho + 0.02), v, ancho, color=color, label=etiqueta)
            dec = 1 if clave == "A" else 2
            for bb, val in zip(barras, v):
                ax.text(bb.get_x() + bb.get_width() / 2, val * 1.01, f"{val:.{dec}f}".replace(".", ","),
                        ha="center", va="bottom", fontsize=9, color=TINTA)
        ax.set_xticks(x); ax.set_xticklabels(TERRENOS, color=TINTA)
        ax.set_ylabel(f"Probabilidad ({unidad})", color=TINTA_SUAVE)
        ax.set_title(PREGUNTAS[clave][2], loc="left", fontsize=10.5, color=TINTA)
        ax.set_ylim(0, p["prob_pct"].max() * 1.18)
        ax.grid(axis="y", color="#ececec"); ax.set_axisbelow(True)
        estilo(ax)
    ejes[0].legend(frameon=False, loc="upper left", fontsize=9.5, labelcolor=TINTA, ncol=2)
    fig.suptitle("Probabilidad para un siniestro típico, según terreno y lluvia",
                 x=0.02, ha="left", fontsize=13, color=TINTA, y=0.97)
    fig.text(0.02, 0.86, "p = 1 / (1 + e^-(b0 + b_lluvia·lluvia)), con el modelo de cada terreno. "
             "Siniestro típico: choque, de día, entre semana, registro completo (B: año 2024).",
             fontsize=9, color=TINTA_SUAVE)
    fig.savefig(AQUI / "figuras" / "probabilidad_tipica.png", dpi=160)

    # ---------------------------------------------------------- resumen ---
    pd.set_option("display.width", 160)
    print(resumen.to_string(index=False))
    print("\nOR de la lluvia:")
    print(or_lluvia.round(3).to_string(index=False))
    for nombre in ["A_general", "B_general"]:
        t = ors[ors["modelo"] == nombre]
        print(f"\n{nombre}:")
        print(t[["variable", "OR", "IC95_inf", "IC95_sup", "p_valor"]].round(3).to_string(index=False))
    print("\nProbabilidad para el siniestro típico (%):")
    print(probs.pivot_table(index=["pregunta", "terreno"], columns="dia_lluvioso",
                            values="prob_pct").round(2).to_string())
