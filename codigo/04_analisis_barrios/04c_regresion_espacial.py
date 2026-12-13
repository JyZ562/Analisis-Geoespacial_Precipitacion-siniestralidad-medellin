"""
Paso 4c - Modelos por barrio: GLM (binomial negativa y binomial) y regresión
espacial (OLS, SAR, SEM).

Temas del curso: modelos lineales generalizados (Poisson, binomial negativa,
logística), regresión lineal (OLS), I de Moran de residuos, modelos
autorregresivos SAR y SEM, comparación de modelos con AIC.

Variables explicativas (por barrio, paso 4a):
    pendiente_10   pendiente media del terreno, en unidades de 10 %
    lluvia_100     lluvia media anual, en unidades de 100 mm

PARTE 1 - ¿Cuántos siniestros hay? (densidad de siniestros con víctimas)
    1a. Poisson vs binomial negativa:
            n_victimas ~ pendiente_10 + lluvia_100 + offset(log(área))
        El offset hace que el modelo explique siniestros POR km².
        exp(b) = razón de tasas (IRR): cuántas veces cambia la densidad.
        Si la varianza es mucho mayor que la media (sobredispersión), Poisson
        no sirve y se usa la binomial negativa.
    1b. Regresión espacial de log_densidad (todos los 267 barrios):
            OLS:  y = Xb + e
            I de Moran de los residuos de OLS: ¿queda dependencia espacial?
            SAR (rezago espacial):  y = rho*W*y + Xb + e
            SEM (error espacial):   y = Xb + u,  u = lambda*W*u + e
        Se escoge el modelo con menor AIC. En el SAR se reportan los efectos
        directo (en el propio barrio) e indirecto (en los vecinos, spillover).

PARTE 2 - ¿Dónde aumenta la lluvia los siniestros? (barrios con >= 30 siniestros)
    Regresión logística por barrio (GLM binomial):
        de los n siniestros del barrio, ¿cuántos ocurrieron en día lluvioso?
        n_lluvioso / n_victimas ~ pendiente_10 + pct_dias_lluviosos
    pct_dias_lluviosos controla que en unos barrios llueve más días que en
    otros. Si el OR de la pendiente es < 1, en los barrios más empinados una
    menor parte de los siniestros ocurre en días lluviosos: la lluvia
    aumenta los siniestros sobre todo en lo plano.
    Luego se mide el I de Moran de los residuos para ver si hace falta un
    modelo espacial.

Entradas: datos/procesados/barrios_analisis.gpkg
Salidas (codigo/04_analisis_barrios/):
    conteo_poisson_nb.csv, regresion_espacial.csv,
    regresion_espacial_comparacion.csv, logistica_barrios.csv,
    regresion_espacial_resumen.txt

Uso:
    pip install statsmodels libpysal esda spreg
    python codigo/04_analisis_barrios/04c_regresion_espacial.py
"""

import sys
import warnings
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from esda.moran import Moran
from spreg import ML_Error, ML_Lag, OLS

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
sys.path.insert(0, str(AQUI))
from pesos import matriz_w  # noqa: E402

np.random.seed(2026)
warnings.filterwarnings("ignore")
X_VARS = ["pendiente_10", "lluvia_100"]
NOMBRES_X = {"pendiente_10": "Pendiente media (+10 %)", "lluvia_100": "Lluvia anual (+100 mm)",
             "pct_dias_lluviosos": "% de días lluviosos (+1 punto)", "CONSTANT": "Constante",
             "W_log_densidad": "rho (W·y)", "lambda": "lambda (W·u)"}

if (AQUI / "regresion_espacial.csv").exists():                 # salidas de la versión anterior
    for viejo in ["regresion_espacial.csv", "regresion_espacial_comparacion.csv"]:
        (AQUI / viejo).unlink()


def coeficientes(nombre, modelo, tipo):
    """Coeficientes, errores y p-valores de un modelo de spreg."""
    pvals = [z[1] for z in (modelo.t_stat if tipo == "OLS" else modelo.z_stat)]
    ee = np.sqrt(np.diag(modelo.vm))
    return [{"modelo": nombre, "variable": NOMBRES_X.get(v, v), "coef": c, "ee": e, "p_valor": p}
            for v, c, e, p in zip(modelo.name_x, modelo.betas.flatten(), ee, pvals)]


if __name__ == "__main__":
    b = gpd.read_file(CARPETA / "barrios_analisis.gpkg")
    b["pendiente_10"] = b["pendiente_media_pct"] / 10
    b["lluvia_100"] = b["lluvia_anual_mm"] / 100
    b["log_area"] = np.log(b["area_km2"])
    w = matriz_w(b)
    salida = []

    # ======================================================= PARTE 1a ===
    formula = "n_victimas ~ pendiente_10 + lluvia_100"
    poisson = smf.glm(formula, data=b, offset=b["log_area"], family=sm.families.Poisson()).fit()
    dispersion = poisson.pearson_chi2 / poisson.df_resid
    nb = smf.negativebinomial(formula, data=b, offset=b["log_area"]).fit(disp=False, maxiter=200)
    filas = []
    for nombre, m in [("Poisson", poisson), ("Binomial negativa", nb)]:
        ic = np.exp(m.conf_int())
        for var in X_VARS:
            filas.append({"modelo": nombre, "variable": NOMBRES_X[var], "IRR": np.exp(m.params[var]),
                          "IC95_inf": ic.loc[var, 0], "IC95_sup": ic.loc[var, 1],
                          "p_valor": m.pvalues[var], "AIC": m.aic})
    conteo = pd.DataFrame(filas)
    conteo.round(4).to_csv(AQUI / "conteo_poisson_nb.csv", index=False)
    mu = nb.predict(offset=b["log_area"])
    alpha = nb.params["alpha"]
    resid_nb = (b["n_victimas"] - mu) / np.sqrt(mu + alpha * mu**2)      # residuos de Pearson
    moran_nb = Moran(resid_nb.to_numpy(), w, permutations=999)
    salida += ["PARTE 1a - Conteo de siniestros con víctimas por barrio (offset log área)",
               f"  Sobredispersión Poisson (chi2 de Pearson / gl) = {dispersion:.1f}  (1 = sin sobredispersión)",
               f"  AIC Poisson = {poisson.aic:.0f}; AIC binomial negativa = {nb.aic:.0f}",
               conteo.round(3).to_string(index=False),
               f"  I de Moran de los residuos de la binomial negativa = {moran_nb.I:.3f} (p = {moran_nb.p_sim:.3f})"]

    # ======================================================= PARTE 1b ===
    y = b[["log_densidad"]].to_numpy()
    X = b[X_VARS].to_numpy()
    ols = OLS(y, X, w=w, moran=True, spat_diag=True, name_y="log_densidad", name_x=X_VARS)
    moran_ols = Moran((y.flatten() - ols.predy.flatten()), w, permutations=999)
    lag = ML_Lag(y, X, w=w, name_y="log_densidad", name_x=X_VARS)
    err = ML_Error(y, X, w=w, name_y="log_densidad", name_x=X_VARS)
    coef = pd.DataFrame(coeficientes("OLS", ols, "OLS") + coeficientes("SAR", lag, "ML")
                        + coeficientes("SEM", err, "ML"))
    coef.round(4).to_csv(AQUI / "regresion_densidad.csv", index=False)
    comparacion = pd.DataFrame([
        {"modelo": "OLS", "AIC": ols.aic, "parametro_espacial": None},
        {"modelo": "SAR", "AIC": lag.aic, "parametro_espacial": lag.rho},
        {"modelo": "SEM", "AIC": err.aic, "parametro_espacial": err.lam},
    ]).round(3)
    comparacion.to_csv(AQUI / "regresion_densidad_aic.csv", index=False)

    # efectos del SAR (W estandarizada por filas): total = b / (1 - rho);
    # directo = promedio de la diagonal de (I - rho W)^-1 por b; indirecto = total - directo
    S = np.linalg.inv(np.eye(w.n) - lag.rho * w.full()[0])
    efectos = []
    for k, var in enumerate(X_VARS):
        beta = lag.betas[k + 1, 0]
        directo, total = np.trace(S) / w.n * beta, beta / (1 - lag.rho)
        efectos.append(f"    {NOMBRES_X[var]}: directo {directo:.4f}, indirecto (vecinos) "
                       f"{total - directo:.4f}, total {total:.4f}")
    mejor = comparacion.loc[comparacion["AIC"].idxmin(), "modelo"]
    salida += ["\nPARTE 1b - log_densidad (267 barrios)",
               f"  OLS: R² = {ols.r2:.3f}; I de Moran de residuos = {moran_ols.I:.3f} (p = {moran_ols.p_sim:.3f})",
               f"  AIC: OLS {ols.aic:.1f} | SAR {lag.aic:.1f} (rho = {lag.rho:.3f}) | "
               f"SEM {err.aic:.1f} (lambda = {err.lam:.3f})  -> menor AIC: {mejor}",
               "  Efectos del SAR:"] + efectos
    salida += ["  Coeficientes:", coef.round(4).to_string(index=False)]

    # ======================================================== PARTE 2 ===
    u = b[b["usar_exceso"] == 1].reset_index(drop=True)
    w_u = matriz_w(u)
    u["n_seco"] = u["n_victimas"] - u["n_lluvioso"]
    logit = smf.glm("n_lluvioso + n_seco ~ pendiente_10 + pct_dias_lluviosos", data=u,
                    family=sm.families.Binomial()).fit()
    ic = np.exp(logit.conf_int())
    tabla_logit = pd.DataFrame({"variable": [NOMBRES_X[v] for v in ["pendiente_10", "pct_dias_lluviosos"]],
                                "OR": np.exp(logit.params[["pendiente_10", "pct_dias_lluviosos"]]).values,
                                "IC95_inf": ic.loc[["pendiente_10", "pct_dias_lluviosos"], 0].values,
                                "IC95_sup": ic.loc[["pendiente_10", "pct_dias_lluviosos"], 1].values,
                                "p_valor": logit.pvalues[["pendiente_10", "pct_dias_lluviosos"]].values})
    tabla_logit.round(4).to_csv(AQUI / "logistica_barrios.csv", index=False)
    moran_logit = Moran(logit.resid_pearson.to_numpy(), w_u, permutations=999)
    # probabilidad de que un siniestro sea en día lluvioso, para barrios de 5 % y 40 % de pendiente
    # (con el % de días lluviosos promedio)
    p_dias = u["pct_dias_lluviosos"].mean()
    prob = {pend: 100 / (1 + np.exp(-(logit.params["Intercept"] + logit.params["pendiente_10"] * pend / 10
                                      + logit.params["pct_dias_lluviosos"] * p_dias)))
            for pend in [5, 40]}
    salida += [f"\nPARTE 2 - Regresión logística por barrio ({len(u)} barrios con >= 30 siniestros)",
               "  n_lluvioso / n_victimas ~ pendiente + % de días lluviosos",
               tabla_logit.round(4).to_string(index=False),
               f"  % de siniestros en día lluvioso predicho (con {p_dias:.1f} % de días lluviosos): "
               f"barrio con 5 % de pendiente = {prob[5]:.1f} %, con 40 % de pendiente = {prob[40]:.1f} %",
               f"  I de Moran de los residuos = {moran_logit.I:.3f} (p = {moran_logit.p_sim:.3f})"]

    texto = "\n".join(salida)
    (AQUI / "regresion_espacial_resumen.txt").write_text(texto, encoding="utf-8")
    print(texto)
