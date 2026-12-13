"""
Paso 4c - Modelos por barrio: binomial negativa y regresión espacial (SAR / SEM).

Temas del curso: modelos lineales generalizados (Poisson, binomial negativa),
regresión lineal (OLS), I de Moran de residuos, modelos autorregresivos SAR y SEM.

Variables explicativas (por barrio, paso 4a):
    pendiente_10   pendiente media del terreno, en unidades de 10 %
    lluvia_100     lluvia media anual, en unidades de 100 mm

PARTE 1 - Conteo de siniestros con víctimas (Poisson vs binomial negativa)
    n_victimas ~ pendiente_10 + lluvia_100 + offset(log(área))
    El offset hace que el modelo explique siniestros POR km² (densidad).
    exp(b) = razón de tasas (IRR): cuántas veces cambia la densidad.
    Si la varianza es mucho mayor que la media (sobredispersión), Poisson
    subestima los errores y se usa la binomial negativa.
    Luego se mide el I de Moran de los residuos: si es significativo, queda
    dependencia espacial sin explicar -> parte 2.

PARTE 2 - Regresión espacial (variable continua), para dos respuestas:
    (a) log_densidad   log(1 + siniestros con víctimas por km² y año)
    (b) z_lluvia       sensibilidad a la lluvia (exceso de siniestros en días lluviosos)

    Pasos (los del curso):
        1. OLS:  y = Xb + e
        2. I de Moran de los residuos de OLS y pruebas de multiplicadores de
           Lagrange (LM): LM-lag y LM-error, y sus versiones robustas.
           La regla de Anselin: si solo una es significativa, usar ese modelo;
           si las dos, mirar las robustas.
        3. SAR (rezago espacial):  y = rho*W*y + Xb + e
              el valor de un barrio depende del de sus vecinos (spillover)
        4. SEM (error espacial):   y = Xb + u,  u = lambda*W*u + e
              la dependencia está en lo no observado (p. ej. el tráfico)
        5. Se comparan con AIC (menor = mejor).
    En SAR, el efecto de X no es solo b: tiene un efecto directo (en el propio
    barrio) e indirecto (en los vecinos, spillover); se reportan ambos.

Entradas: datos/procesados/barrios_analisis.gpkg
Salidas (codigo/04_analisis_barrios/):
    conteo_poisson_nb.csv, regresion_espacial.csv, regresion_espacial_resumen.txt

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

X_VARS = ["pendiente_10", "lluvia_100"]
NOMBRES_X = {"pendiente_10": "Pendiente media (+10 %)", "lluvia_100": "Lluvia anual (+100 mm)"}
np.random.seed(2026)
warnings.filterwarnings("ignore")


def filas_spreg(nombre, y_nombre, modelo, tipo):
    """Extrae coeficientes, errores y p-valores de un modelo spreg."""
    nombres = modelo.name_x
    coef = modelo.betas.flatten()
    ee = np.sqrt(np.diag(modelo.vm))
    pvals = [z[1] for z in (modelo.t_stat if tipo == "OLS" else modelo.z_stat)]
    filas = []
    for k, var in enumerate(nombres):
        filas.append({"respuesta": y_nombre, "modelo": nombre, "variable": var,
                      "coef": coef[k], "ee": ee[k], "p_valor": pvals[k]})
    return filas


if __name__ == "__main__":
    b = gpd.read_file(CARPETA / "barrios_analisis.gpkg")
    b["pendiente_10"] = b["pendiente_media_pct"] / 10
    b["lluvia_100"] = b["lluvia_anual_mm"] / 100
    b["log_area"] = np.log(b["area_km2"])
    w = matriz_w(b)
    salida = []

    # ======================================================== PARTE 1 ===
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
    salida.append("PARTE 1 - Conteo de siniestros con víctimas por barrio (offset log área)")
    salida.append(f"  Sobredispersión Poisson (chi2 de Pearson / gl) = {dispersion:.1f}  (1 = sin sobredispersión)")
    salida.append(f"  alpha de la binomial negativa = {alpha:.3f}")
    salida.append(f"  AIC Poisson = {poisson.aic:.0f}; AIC binomial negativa = {nb.aic:.0f}")
    salida.append(conteo.round(3).to_string(index=False))
    salida.append(f"  I de Moran de los residuos de la binomial negativa = {moran_nb.I:.3f} "
                  f"(p = {moran_nb.p_sim:.3f})")

    # ======================================================== PARTE 2 ===
    X = b[X_VARS].to_numpy()
    filas, resumen = [], []
    for y_nombre in ["log_densidad", "z_lluvia"]:
        y = b[[y_nombre]].to_numpy()
        ols = OLS(y, X, w=w, spat_diag=True, moran=True, name_y=y_nombre, name_x=X_VARS)
        lag = ML_Lag(y, X, w=w, name_y=y_nombre, name_x=X_VARS)
        err = ML_Error(y, X, w=w, name_y=y_nombre, name_x=X_VARS)
        filas += filas_spreg("OLS", y_nombre, ols, "OLS")
        filas += filas_spreg("SAR", y_nombre, lag, "ML")
        filas += filas_spreg("SEM", y_nombre, err, "ML")

        # efectos directo / indirecto / total del SAR (W estandarizada por filas):
        #   total = b / (1 - rho); directo ≈ promedio de la diagonal de (I - rho W)^-1 * b
        rho = lag.rho
        n = w.n
        S = np.linalg.inv(np.eye(n) - rho * w.full()[0])
        efectos = []
        for k, var in enumerate(X_VARS):
            beta = lag.betas[k + 1, 0]
            directo = np.trace(S) / n * beta
            total = beta / (1 - rho)
            efectos.append(f"    {NOMBRES_X[var]}: directo {directo:.4f}, indirecto (vecinos) "
                           f"{total - directo:.4f}, total {total:.4f}")

        mi = ols.moran_res
        resumen.append({
            "respuesta": y_nombre, "R2_OLS": ols.r2, "AIC_OLS": ols.aic, "AIC_SAR": lag.aic,
            "AIC_SEM": err.aic, "rho_SAR": rho, "lambda_SEM": err.lam,
            "Moran_residuos_OLS": mi[0], "p_Moran_residuos": mi[2],
            "LM_lag_p": ols.lm_lag[1], "LM_error_p": ols.lm_error[1],
            "RLM_lag_p": ols.rlm_lag[1], "RLM_error_p": ols.rlm_error[1],
        })
        salida.append(f"\nPARTE 2 - {y_nombre}")
        salida.append(f"  OLS: R² = {ols.r2:.3f}; I de Moran de residuos = {mi[0]:.3f} (p = {mi[2]:.4f})")
        salida.append(f"  LM-lag p = {ols.lm_lag[1]:.4f}; LM-error p = {ols.lm_error[1]:.4f}; "
                      f"robusto LM-lag p = {ols.rlm_lag[1]:.4f}; robusto LM-error p = {ols.rlm_error[1]:.4f}")
        salida.append(f"  AIC: OLS {ols.aic:.1f} | SAR {lag.aic:.1f} (rho = {rho:.3f}) | "
                      f"SEM {err.aic:.1f} (lambda = {err.lam:.3f})")
        salida.append("  Efectos del SAR:")
        salida += efectos

    coef = pd.DataFrame(filas)
    coef["variable"] = coef["variable"].map({**NOMBRES_X, "CONSTANT": "Constante",
                                             "W_" + "log_densidad": "rho (W·y)",
                                             "W_" + "z_lluvia": "rho (W·y)",
                                             "lambda": "lambda (W·u)"}).fillna(coef["variable"])
    coef.round(4).to_csv(AQUI / "regresion_espacial.csv", index=False)
    pd.DataFrame(resumen).round(4).to_csv(AQUI / "regresion_espacial_comparacion.csv", index=False)
    salida.append("\nCoeficientes:")
    salida.append(coef.round(4).to_string(index=False))

    texto = "\n".join(salida)
    (AQUI / "regresion_espacial_resumen.txt").write_text(texto, encoding="utf-8")
    print(texto)
