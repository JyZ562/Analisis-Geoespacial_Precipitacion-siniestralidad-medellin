"""
Paso 2a - Densidad kernel (KDE) de siniestros: días secos vs días lluviosos.

Tema del curso: Patrones de puntos -> Kernel Density Estimation (KDE).

Idea:
    El KDE convierte los puntos en una superficie continua de densidad: cada
    siniestro "reparte" su peso alrededor con una campana gaussiana de ancho h
    (ancho de banda). Donde hay muchos siniestros juntos la superficie es alta.

    Se hacen dos superficies, una con los siniestros de días secos y otra con
    los de días lluviosos (> 1 mm, paso 1c). Para poder compararlas aunque
    tengan distinto número de puntos, cada una se expresa como PROPORCIÓN:
    qué porcentaje de los siniestros de ese grupo cae en cada km².
    La resta (lluvioso - seco) muestra dónde se concentra relativamente más
    la siniestralidad cuando llueve (rojo) o cuando está seco (azul).

Área de estudio:
    Solo la zona urbana (barrios tipo "urbano", 97 % de los siniestros). Los
    corregimientos son muy grandes y casi vacíos y distorsionarían el análisis.

Cálculo:
    1. Se cuentan los siniestros en una grilla de 50 m (histograma 2D).
    2. Se suaviza con un filtro gaussiano de desviación h = 250 m. Esto es
       equivalente a un KDE gaussiano, pero mucho más rápido con 79.000 puntos.

Entradas (datos/procesados/):
    siniestros_preparados.gpkg, barrios.gpkg

Salidas:
    codigo/02_patrones_puntos/figuras/kde_seco_lluvioso.png
    codigo/02_patrones_puntos/comunas_exceso_lluvia.csv
    datos/procesados/area_urbana.gpkg   (se reutiliza en 02b y 02c)

Uso:
    python codigo/02_patrones_puntos/02a_kde_seco_lluvioso.py
"""

from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from scipy.ndimage import gaussian_filter
from shapely import contains_xy

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
FIGURA = AQUI / "figuras" / "kde_seco_lluvioso.png"
FIGURA.parent.mkdir(exist_ok=True)

CELDA = 50.0         # m
H = 250.0            # m, ancho de banda del kernel gaussiano

TINTA, TINTA_SUAVE = "#1f1f1f", "#5c5c5c"
AZULES = LinearSegmentedColormap.from_list(
    "azules", ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])
DIVERGENTE = LinearSegmentedColormap.from_list(          # azul (seco) - gris - rojo (lluvioso)
    "div", ["#1757ac", "#6aabf1", "#efefef", "#f2827a", "#b8261c"])


def kde_proporcion(x, y, xedges, yedges, h=H, celda=CELDA):
    """KDE por suavizado gaussiano, en % de los puntos del grupo por km²."""
    conteo, _, _ = np.histogram2d(y, x, bins=[yedges, xedges])
    densidad = gaussian_filter(conteo, sigma=h / celda, mode="constant")
    area_celda_km2 = (celda / 1000) ** 2
    return densidad / len(x) * 100 / area_celda_km2


if __name__ == "__main__":
    siniestros = gpd.read_file(CARPETA / "siniestros_preparados.gpkg")
    barrios = gpd.read_file(CARPETA / "barrios.gpkg")

    urbano = barrios[barrios["tipo"] == "urbano"]
    area = urbano.union_all()
    gpd.GeoDataFrame({"zona": ["urbana"]}, geometry=[area], crs=barrios.crs).to_file(
        CARPETA / "area_urbana.gpkg", driver="GPKG")
    s = siniestros[siniestros["tipo"] == "urbano"]

    xmin, ymin, xmax, ymax = area.bounds
    xedges = np.arange(xmin - 500, xmax + 500 + CELDA, CELDA)
    yedges = np.arange(ymin - 500, ymax + 500 + CELDA, CELDA)
    xc = (xedges[:-1] + xedges[1:]) / 2
    yc = (yedges[:-1] + yedges[1:]) / 2
    gx, gy = np.meshgrid(xc, yc)
    dentro = contains_xy(area, gx, gy)

    seco = s[s["dia_lluvioso"] == 0]
    lluv = s[s["dia_lluvioso"] == 1]
    k_seco = kde_proporcion(seco.geometry.x.to_numpy(), seco.geometry.y.to_numpy(), xedges, yedges)
    k_lluv = kde_proporcion(lluv.geometry.x.to_numpy(), lluv.geometry.y.to_numpy(), xedges, yedges)
    dif = k_lluv - k_seco
    for k in (k_seco, k_lluv, dif):
        k[~dentro] = np.nan

    # ---------------------------------------------------------- figura ---
    fig, ejes = plt.subplots(1, 3, figsize=(15, 6.6), facecolor="white")
    fig.subplots_adjust(left=0.01, right=0.99, top=0.82, bottom=0.07, wspace=0.08)
    vmax = np.nanpercentile(np.r_[k_seco[dentro], k_lluv[dentro]], 99.5)
    lim = np.nanpercentile(np.abs(dif[dentro]), 99.5)
    paneles = [
        (k_seco, f"A. Días secos ({len(seco):,} siniestros)".replace(",", "."),
         AZULES, dict(vmin=0, vmax=vmax), "% de los siniestros del grupo por km²"),
        (k_lluv, f"B. Días lluviosos > 1 mm ({len(lluv):,})".replace(",", "."),
         AZULES, dict(vmin=0, vmax=vmax), "% de los siniestros del grupo por km²"),
        (dif, "C. Diferencia: lluvioso − seco",
         DIVERGENTE, dict(norm=TwoSlopeNorm(0, -lim, lim)), "puntos porcentuales por km²"),
    ]
    for ax, (z, titulo, cmap, escala, etiqueta) in zip(ejes, paneles):
        im = ax.pcolormesh(xc, yc, z, cmap=cmap, shading="nearest", rasterized=True, **escala)
        urbano.boundary.plot(ax=ax, color="white", linewidth=0.25, alpha=0.6)
        gpd.GeoSeries([area]).boundary.plot(ax=ax, color=TINTA_SUAVE, linewidth=0.8)
        ax.set_title(titulo, loc="left", fontsize=11.5, color=TINTA)
        ax.set_aspect("equal"); ax.set_axis_off()
        barra = fig.colorbar(im, ax=ax, orientation="horizontal", shrink=0.8, pad=0.02,
                             extend="both" if cmap is DIVERGENTE else "max")
        barra.set_label(etiqueta, color=TINTA_SUAVE, fontsize=9)
        barra.outline.set_visible(False)
        barra.ax.tick_params(labelsize=8, colors=TINTA_SUAVE, length=0)
    fig.text(0.99, 0.03, "C: rojo = la zona pesa más cuando llueve; azul = pesa más en seco. "
             "Ojo: parte del patrón se debe a que en el sur y occidente llueve más días.",
             ha="right", fontsize=8.5, color=TINTA_SUAVE)
    fig.suptitle(f"Densidad kernel (KDE gaussiano, h = {H:.0f} m) de los siniestros urbanos, 2022–2024",
                 x=0.01, ha="left", fontsize=13.5, color=TINTA, y=0.97)
    fig.savefig(FIGURA, dpi=160)

    # ---------------------------------------------------------- resumen ---
    def pico(k):
        i = np.nanargmax(k)
        return gx.flat[i], gy.flat[i], np.nanmax(k)

    def barrio_en(x, y):
        hit = urbano[urbano.contains(gpd.points_from_xy([x], [y], crs=urbano.crs)[0])]
        return hit["barrio_cat"].iloc[0] if len(hit) else "?"

    for nombre, k in [("seco", k_seco), ("lluvioso", k_lluv)]:
        x, y, v = pico(k)
        print(f"Máxima densidad, días {nombre:<9}: {v:5.2f} %/km² en {barrio_en(x, y)}")
    x, y, v = pico(dif)
    print(f"Mayor aumento relativo con lluvia:  +{v:.2f} pp/km² en {barrio_en(x, y)}")
    x, y, v = pico(-dif)
    print(f"Mayor aumento relativo en seco:     +{v:.2f} pp/km² en {barrio_en(x, y)}")
    r = np.corrcoef(k_seco[dentro], k_lluv[dentro])[0, 1]
    print(f"Correlación entre las dos superficies: r = {r:.3f}")
    # ------------------------------------------------ comparación justa por comuna ---
    # Una comuna donde llueve más días tendrá, por simple azar, más siniestros en
    # días lluviosos. Además, 2022 fue mucho más lluvioso que 2023 y 2024 y es el
    # único año con siniestros de "solo daños" (desde 2023 la base solo trae
    # siniestros con víctimas), así que también hay que controlar el año.
    #
    # Por eso se compara, en cada comuna:
    #     observado = % de sus siniestros que ocurrió en día lluvioso
    #     esperado  = % que se esperaría si los siniestros no dependieran de la
    #                 lluvia = promedio de los % de días lluviosos de cada año en
    #                 esa comuna, ponderado por cuántos siniestros tuvo cada año.
    #     exceso    = observado - esperado (puntos porcentuales)
    # El % de días lluviosos se calcula con el mismo IDW del paso 1c, en el
    # centroide de cada comuna, día por día.
    # Se hace con todos los siniestros y solo con los que tienen víctimas
    # (heridos o muertos), que son comparables entre los tres años.
    import sys
    from importlib import import_module
    import pandas as pd
    sys.path.insert(0, str(RAIZ / "codigo" / "01_preparacion"))
    idw = import_module("01c_lluvia_siniestros_idw").idw

    estaciones = gpd.read_file(CARPETA / "estaciones_siata.gpkg").set_index("codigo")
    lluvia = pd.read_csv(CARPETA / "lluvia_diaria_estaciones.csv", parse_dates=["fecha"])
    comunas = urbano.dissolve("comuna_cat")
    xy_com = np.column_stack([comunas.centroid.x, comunas.centroid.y])
    filas = []
    for fecha, d in lluvia.groupby("fecha"):
        e = estaciones.loc[d["codigo"]]
        valores, _ = idw(np.column_stack([e.geometry.x, e.geometry.y]),
                         d["lluvia_mm"].to_numpy(), xy_com)
        filas.append(pd.DataFrame({"comuna_cat": comunas.index, "anio": fecha.year,
                                   "lluvioso": valores > 1.0}))
    p_dias = pd.concat(filas).groupby(["comuna_cat", "anio"])["lluvioso"].mean()

    def exceso(datos, sufijo):
        n = datos.groupby(["comuna_cat", "anio"]).size()
        esperado = (n * p_dias.reindex(n.index)).groupby("comuna_cat").sum() / n.groupby("comuna_cat").sum()
        observado = datos.groupby("comuna_cat")["dia_lluvioso"].mean()
        t = pd.DataFrame({f"siniestros_{sufijo}": n.groupby("comuna_cat").sum(),
                          f"observado_{sufijo}": observado * 100,
                          f"esperado_{sufijo}": esperado * 100})
        t[f"exceso_{sufijo}"] = t[f"observado_{sufijo}"] - t[f"esperado_{sufijo}"]
        n_tot = datos.groupby("anio").size()
        p_tot = (datos.groupby(["comuna_cat", "anio"]).size() * p_dias.reindex(n.index)).sum() / len(datos)
        print(f"Urbano ({sufijo}): observado {datos['dia_lluvioso'].mean() * 100:.1f} % en día lluvioso, "
              f"esperado {p_tot * 100:.1f} % -> exceso {(datos['dia_lluvioso'].mean() - p_tot) * 100:+.1f} pp")
        return t

    print("\n% de días lluviosos por año (promedio de comunas):")
    print((p_dias.groupby("anio").mean() * 100).round(1).to_string())
    victimas = s[s["gravedad"] != "SOLO DAÑOS"]
    tabla = exceso(s, "todos").join(exceso(victimas, "victimas"))
    tabla = (tabla[tabla["siniestros_todos"] >= 500].round(1)
             .sort_values("exceso_victimas", ascending=False))
    tabla.to_csv(AQUI / "comunas_exceso_lluvia.csv")
    print("\nComunas (>= 500 siniestros):")
    print(tabla.to_string())
