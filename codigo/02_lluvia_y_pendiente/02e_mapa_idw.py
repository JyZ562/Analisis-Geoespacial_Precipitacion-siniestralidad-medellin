"""
Paso 2e - Mapa de la interpolación IDW de la lluvia.

Qué hace:
    Dibuja dos mapas de la superficie de lluvia interpolada con IDW, con la
    misma función idw() del paso 2c:
        A. Lluvia media diaria 2022-2024: IDW de la lluvia promedio de cada estación.
        B. El día más lluvioso del periodo, con los siniestros de ese día encima.

    La superficie se recorta con el límite oficial de Medellín (paso 2d) y
    encima se dibujan los barrios y veredas.

Entradas (datos/procesados/):
    estaciones_siata.gpkg, lluvia_diaria_estaciones.csv,
    siniestros_preparados.gpkg, barrios.gpkg, limite_medellin.gpkg

Salida:
    codigo/02_lluvia_y_pendiente/figuras/mapa_idw.png

Uso:
    pip install matplotlib
    python codigo/02_lluvia_y_pendiente/02e_mapa_idw.py
"""

import sys
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap
from shapely import contains_xy

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
from importlib import import_module
idw = import_module("02c_lluvia_siniestros_idw").idw     # misma función del paso 2c

RAIZ = AQUI.parents[1]
CARPETA = RAIZ / "datos" / "procesados"
SALIDA = AQUI / "figuras" / "mapa_idw.png"
SALIDA.parent.mkdir(exist_ok=True)

TAMANO_CELDA = 150      # m, resolución de la grilla interpolada

# Escala secuencial de un solo tono (azul, claro -> oscuro)
AZULES = LinearSegmentedColormap.from_list(
    "azules", ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"])
TINTA = "#1f1f1f"
TINTA_SUAVE = "#5c5c5c"


def grilla_en_area(area, celda=TAMANO_CELDA):
    """Centros de una grilla regular y máscara de los que caen dentro del área."""
    xmin, ymin, xmax, ymax = area.bounds
    xs = np.arange(xmin, xmax + celda, celda)
    ys = np.arange(ymin, ymax + celda, celda)
    gx, gy = np.meshgrid(xs, ys)
    dentro = contains_xy(area, gx, gy)
    return xs, ys, gx, gy, dentro


def superficie(xy_est, valores, gx, gy, dentro):
    """Interpola con IDW sobre la grilla; fuera del área queda vacío (NaN)."""
    z = np.full(gx.shape, np.nan)
    puntos = np.column_stack([gx[dentro], gy[dentro]])
    z[dentro], _ = idw(xy_est, valores, puntos)
    return z


def dibujar(ax, xs, ys, z, titulo, etiqueta_barra, estaciones):
    malla = ax.pcolormesh(xs, ys, z, cmap=AZULES, shading="nearest", rasterized=True)
    ax.scatter(estaciones.geometry.x, estaciones.geometry.y, marker="^", s=38,
               facecolor="white", edgecolor=TINTA, linewidth=0.9, zorder=4,
               label="Estación SIATA")
    ax.set_title(titulo, loc="left", fontsize=11.5, color=TINTA, pad=8)
    ax.set_aspect("equal")
    ax.set_xticks([]); ax.set_yticks([])
    for borde in ax.spines.values():
        borde.set_visible(False)
    barra = plt.colorbar(malla, ax=ax, shrink=0.72, pad=0.02)
    barra.set_label(etiqueta_barra, color=TINTA_SUAVE, fontsize=9)
    barra.outline.set_visible(False)
    barra.ax.tick_params(labelsize=8, colors=TINTA_SUAVE, length=0)
    return malla


if __name__ == "__main__":
    estaciones = gpd.read_file(CARPETA / "estaciones_siata.gpkg")
    lluvia = pd.read_csv(CARPETA / "lluvia_diaria_estaciones.csv", parse_dates=["fecha"])
    siniestros = gpd.read_file(CARPETA / "siniestros_preparados.gpkg")
    barrios = gpd.read_file(CARPETA / "barrios.gpkg")
    siniestros["fecha"] = pd.to_datetime(siniestros["fecha"])

    # área de dibujo: límite oficial de Medellín
    area = gpd.read_file(CARPETA / "limite_medellin.gpkg").geometry.iloc[0]
    xs, ys, gx, gy, dentro = grilla_en_area(area)
    est_cerca = estaciones[estaciones.distance(area) < 3000]      # solo para dibujar

    xy_todas = np.column_stack([estaciones.geometry.x, estaciones.geometry.y])

    # A. lluvia media diaria por estación
    z_media = superficie(xy_todas, estaciones["lluvia_media_mm_dia"].to_numpy(), gx, gy, dentro)

    # B. día más lluvioso (mayor promedio entre estaciones)
    dia = lluvia.groupby("fecha")["lluvia_mm"].mean().idxmax()
    datos_dia = lluvia[lluvia["fecha"] == dia].set_index("codigo")
    est_dia = estaciones.set_index("codigo").loc[datos_dia.index]
    xy_dia = np.column_stack([est_dia.geometry.x, est_dia.geometry.y])
    z_dia = superficie(xy_dia, datos_dia["lluvia_mm"].to_numpy(), gx, gy, dentro)
    sin_dia = siniestros[(siniestros["fecha"] == dia) & (siniestros["con_victimas"] == 1)]

    # --------------------------------------------------------- figura ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6.6), facecolor="white")
    dibujar(ax1, xs, ys, z_media, "A. Lluvia media diaria, 2022–2024",
            "mm/día", est_cerca)
    dibujar(ax2, xs, ys, z_dia,
            f"B. Día más lluvioso: {dia:%d/%m/%Y} ({len(sin_dia)} siniestros con víctimas)",
            "mm en el día", est_cerca)
    ax2.scatter(sin_dia.geometry.x, sin_dia.geometry.y, s=14, color=TINTA,
                edgecolor="white", linewidth=0.6, zorder=3, label="Siniestro de ese día")

    for ax in (ax1, ax2):
        barrios.boundary.plot(ax=ax, color="white", linewidth=0.35, alpha=0.7, zorder=2)
        gpd.GeoSeries([area]).boundary.plot(ax=ax, color=TINTA_SUAVE, linewidth=0.8, zorder=2)
        ax.set_xlabel(""); ax.set_ylabel("")
        ax.set_xlim(area.bounds[0], area.bounds[2])
        ax.set_ylim(area.bounds[1], area.bounds[3])
    # una sola leyenda, debajo de los mapas, para no tapar estaciones
    marcas, nombres = ax2.get_legend_handles_labels()
    fig.legend(marcas, nombres, loc="lower center", ncol=2, frameon=False,
               fontsize=9.5, labelcolor=TINTA, bbox_to_anchor=(0.5, 0.045))

    fig.suptitle("Interpolación IDW de la lluvia SIATA en Medellín (6 estaciones más cercanas, p = 2)",
                 x=0.02, ha="left", fontsize=13.5, color=TINTA, y=0.975)
    fig.text(0.02, 0.025,
             f"Grilla de {TAMANO_CELDA} m · EPSG:3116 · Líneas blancas: barrios y veredas (GeoMedellín). "
             "Donde hay pocas estaciones (bordes rurales), la superficie es menos confiable.",
             fontsize=8.5, color=TINTA_SUAVE)
    fig.tight_layout(rect=(0, 0.09, 1, 0.95))
    fig.savefig(SALIDA, dpi=160)

    print(f"Mapa guardado en {SALIDA.relative_to(RAIZ)}")
    print(f"Día más lluvioso: {dia:%Y-%m-%d}, lluvia media entre estaciones "
          f"{datos_dia['lluvia_mm'].mean():.1f} mm, máx {datos_dia['lluvia_mm'].max():.1f} mm")
    print(f"Lluvia media diaria interpolada: {np.nanmin(z_media):.1f} a {np.nanmax(z_media):.1f} mm/día")
