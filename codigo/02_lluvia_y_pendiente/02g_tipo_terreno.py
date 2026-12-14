"""
Paso 2g - Clasificar la pendiente en tipo de terreno (INVÍAS).

Criterio: Manual de Diseño Geométrico de Carreteras (INVÍAS), clasificación de
las carreteras según el tipo de terreno, por la "pendiente máxima media de las
líneas de máxima pendiente del terreno":

    Plano (P)        0 - 5 %
    Ondulado (O)     5 - 25 %
    Montañoso (M)   25 - 75 %
    Escarpado (E)    > 75 %

La pendiente que se clasifica es la del terreno calculada en el paso 2f
(DTM, celdas de 5 m), que corresponde a la inclinación natural del terreno y
no a la pendiente longitudinal de la vía. Los límites se toman así:
0-5 incluye el 5, 5-25 incluye el 25 y 25-75 incluye el 75.

Qué hace:
    1. Clasifica la pendiente en el punto de cada siniestro -> terreno
    2. Clasifica la pendiente media de cada barrio/vereda -> terreno_barrio
    3. Imprime, para la base de análisis (siniestros con víctimas), cuántos
       hay en cada tipo de terreno y qué % tuvo muertos en días secos y
       lluviosos (descriptivo; el análisis con controles está en el paso 4).

Entradas y salidas (datos/procesados/):
    siniestros_preparados.gpkg   se le agrega la columna terreno
    barrios.gpkg                 se le agrega la columna terreno_barrio

Uso:
    python codigo/02_lluvia_y_pendiente/02g_tipo_terreno.py
"""

from pathlib import Path

import geopandas as gpd
import pandas as pd

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "datos" / "procesados"

LIMITES = [-0.001, 5, 25, 75, float("inf")]
TIPOS = ["Plano", "Ondulado", "Montañoso", "Escarpado"]


def tipo_terreno(pendiente: pd.Series) -> pd.Series:
    """Pendiente (%) -> tipo de terreno INVÍAS (categoría ordenada)."""
    return pd.cut(pendiente, bins=LIMITES, labels=TIPOS, right=True)


if __name__ == "__main__":
    siniestros = gpd.read_file(CARPETA / "siniestros_preparados.gpkg")
    barrios = gpd.read_file(CARPETA / "barrios.gpkg")

    siniestros["terreno"] = tipo_terreno(siniestros["pendiente_pct"]).astype(str)
    barrios["terreno_barrio"] = tipo_terreno(barrios["pendiente_media_pct"]).astype(str)

    siniestros.to_file(CARPETA / "siniestros_preparados.gpkg", driver="GPKG")
    barrios.to_file(CARPETA / "barrios.gpkg", driver="GPKG")

    # ---------------------------------------------------------- resumen ---
    orden = pd.CategoricalDtype(TIPOS, ordered=True)
    base = siniestros[siniestros["con_victimas"] == 1].copy()      # base de análisis
    base["muerto"] = (base["gravedad"] == "MUERTO").astype(int)
    t = base["terreno"].astype(orden)

    tabla = pd.DataFrame({
        "siniestros": t.value_counts().reindex(TIPOS),
        "% del total": (t.value_counts(normalize=True).reindex(TIPOS) * 100).round(1),
        "muertos": base.groupby(t, observed=False)["muerto"].sum(),
        "% con muertos, día seco": (base[base["dia_lluvioso"] == 0]
                                    .groupby(t, observed=False)["muerto"].mean() * 100).round(2),
        "% con muertos, día lluvioso": (base[base["dia_lluvioso"] == 1]
                                        .groupby(t, observed=False)["muerto"].mean() * 100).round(2),
    })
    print("Siniestros con víctimas por tipo de terreno (INVÍAS):")
    print(tabla.to_string())

    tb = barrios["terreno_barrio"].astype(orden)
    print("\nBarrios y veredas por tipo de terreno (pendiente media):")
    print(pd.crosstab(tb, barrios["tipo"]).reindex(TIPOS).to_string())
