"""
Paso 2f - Pendiente del terreno: ráster de pendiente y valor en cada siniestro.

Datos de entrada:
    Modelo digital de terreno (DTM) de Medellín a 1 m, en 21 teselas GeoTIFF
    (dem_medellin_00_00.tif ... dem_medellin_06_02.tif), en MAGNA-SIRGAS 2018
    Origen Nacional (EPSG:9377). Las teselas no traen el CRS dentro del .tif
    (viene en el .xml), por eso se asigna aquí.
    Es un modelo de TERRENO: los edificios están removidos, así que la
    pendiente es la del suelo/vía y no la de los techos.

    El DTM pesa 1,7 GB y no cabe en GitHub: se guarda en datos/dem/ en el
    computador (esa carpeta está en .gitignore).

Qué hace:
    1. Arma un mosaico de las 21 teselas remuestreado a 5 m, promediando los
       25 píxeles de 1 m de cada celda (Resampling.average). A 1 m la
       pendiente sale muy ruidosa (bordillos, andenes, restos de edificios);
       a 5 m representa mejor la inclinación de la vía.
    2. Calcula la pendiente en % con el método de Horn (el mismo que usan
       ArcGIS y QGIS): usa los 8 vecinos de cada celda.

           dz/dx = [(c + 2f + i) - (a + 2d + g)] / (8 * tamaño_celda)
           dz/dy = [(g + 2h + i) - (a + 2b + c)] / (8 * tamaño_celda)
           pendiente (%) = 100 * raíz( (dz/dx)^2 + (dz/dy)^2 )

           ventana 3x3:   a b c
                          d e f
                          g h i
    3. Toma la pendiente en el punto de cada siniestro (muestreo del ráster).
    4. Calcula la pendiente media de cada barrio/vereda (estadística zonal),
       que se usa en el análisis por barrio (paso 5).

Entradas:
    datos/dem/**/dem_medellin_*.tif
    datos/procesados/siniestros_preparados.gpkg   (paso 2d)
    datos/procesados/barrios.gpkg                 (paso 2d)

Salidas (datos/procesados/):
    pendiente_5m.tif               pendiente en %, 5 m, EPSG:9377
    dem_5m.tif                     elevación a 5 m (metros, entero), EPSG:9377
    Si el DEM de 1 m no está en datos/dem/, el script usa estos dos archivos
    (que sí están en GitHub) para los pasos 3 y 4.
    siniestros_preparados.gpkg     se le agrega la columna pendiente_pct
    barrios.gpkg                   se le agregan pendiente_media_pct y elevacion_media_m
    codigo/02_lluvia_y_pendiente/figuras/mapa_pendiente.png

Uso:
    pip install rasterio
    python codigo/02_lluvia_y_pendiente/02f_pendiente_siniestros.py
"""

import glob
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
import rasterio
from rasterio.crs import CRS
from rasterio.enums import Resampling
from rasterio.features import rasterize
from rasterio.transform import from_origin

RAIZ = Path(__file__).resolve().parents[2]
CARPETA_DEM = RAIZ / "datos" / "dem"
CARPETA = RAIZ / "datos" / "procesados"

CELDA = 5.0                       # m, resolución del mosaico y de la pendiente
CRS_DEM = CRS.from_epsg(9377)     # MAGNA-SIRGAS 2018 / Origen Nacional
NODATA = -9999.0


# ------------------------------------------------------ 1. mosaico a 5 m ---
def mosaico_promedio(teselas, celda=CELDA):
    """Une las teselas en una sola grilla de 'celda' m promediando los píxeles."""
    limites = [rasterio.open(t).bounds for t in teselas]
    oeste = min(b.left for b in limites)
    norte = max(b.top for b in limites)
    este = max(b.right for b in limites)
    sur = min(b.bottom for b in limites)
    ancho = int(np.ceil((este - oeste) / celda))
    alto = int(np.ceil((norte - sur) / celda))
    transform = from_origin(oeste, norte, celda, celda)

    suma = np.zeros((alto, ancho), dtype="float64")
    peso = np.zeros((alto, ancho), dtype="float64")
    for t in teselas:
        with rasterio.open(t) as src:
            f = int(round(celda / src.res[0]))               # 5 píxeles de 1 m por celda
            alto_t, ancho_t = src.height // f, src.width // f
            # lectura reducida: cada celda es el promedio de f x f píxeles (ignora nodata)
            datos = src.read(1, out_shape=(alto_t, ancho_t), masked=True,
                             resampling=Resampling.average)
            fila0 = int(round((norte - src.bounds.top) / celda))
            col0 = int(round((src.bounds.left - oeste) / celda))
            valido = ~np.ma.getmaskarray(datos)
            bloque = (slice(fila0, fila0 + alto_t), slice(col0, col0 + ancho_t))
            suma[bloque][valido] += datos.data[valido]
            peso[bloque][valido] += 1
    dem = np.where(peso > 0, suma / np.maximum(peso, 1), np.nan).astype("float32")
    return dem, transform


# -------------------------------------------------- 2. pendiente (Horn) ---
def pendiente_horn(dem, celda=CELDA):
    """Pendiente en % con el método de Horn. Los bordes quedan como NaN."""
    z = np.pad(dem, 1, constant_values=np.nan)
    a, b, c = z[:-2, :-2], z[:-2, 1:-1], z[:-2, 2:]
    d, f = z[1:-1, :-2], z[1:-1, 2:]
    g, h, i = z[2:, :-2], z[2:, 1:-1], z[2:, 2:]
    dzdx = ((c + 2 * f + i) - (a + 2 * d + g)) / (8 * celda)
    dzdy = ((g + 2 * h + i) - (a + 2 * b + c)) / (8 * celda)
    return (100 * np.hypot(dzdx, dzdy)).astype("float32")


# ----------------------------------------------------------- principal ---
if __name__ == "__main__":
    # glob(recursive=True) también entra a carpetas que sean accesos directos o enlaces
    teselas = sorted(glob.glob(str(CARPETA_DEM / "**" / "dem_medellin_*.tif"), recursive=True))
    if teselas:
        print(f"Teselas del DEM: {len(teselas)}")
        dem, transform = mosaico_promedio(teselas)
        pendiente = np.round(pendiente_horn(dem), 1)  # 0,1 % de precisión basta y el archivo pesa menos

        perfil = dict(driver="GTiff", height=pendiente.shape[0], width=pendiente.shape[1],
                      count=1, dtype="float32", crs=CRS_DEM, transform=transform,
                      nodata=NODATA, compress="deflate", predictor=3, tiled=True)
        with rasterio.open(CARPETA / "pendiente_5m.tif", "w", **perfil) as dst:
            dst.write(np.where(np.isnan(pendiente), NODATA, pendiente), 1)
        # elevación a 5 m redondeada al metro (para el promedio por barrio sin el DEM de 1 m)
        perfil_dem = dict(perfil, dtype="int16", nodata=-32768, predictor=2)
        with rasterio.open(CARPETA / "dem_5m.tif", "w", **perfil_dem) as dst:
            dst.write(np.where(np.isnan(dem), -32768, np.round(dem)).astype("int16"), 1)
        dem = np.round(dem)          # mismo redondeo que dem_5m.tif: resultados iguales con o sin el DEM
    else:
        # Sin el DEM de 1 m (pesa 1,7 GB y no está en GitHub) se usan los rásteres de 5 m
        # que este mismo script ya generó y que sí están en el repositorio.
        print(f"No se encontró el DEM en {CARPETA_DEM}: se usan pendiente_5m.tif y dem_5m.tif")
        with rasterio.open(CARPETA / "pendiente_5m.tif") as src:
            pendiente = src.read(1, masked=True).filled(np.nan).astype("float32")
            transform = src.transform
        with rasterio.open(CARPETA / "dem_5m.tif") as src:
            dem = src.read(1, masked=True).astype("float32").filled(np.nan)

    # 3. pendiente en cada siniestro (los puntos se pasan al CRS del ráster)
    siniestros = gpd.read_file(CARPETA / "siniestros_preparados.gpkg")
    pts = siniestros.to_crs(CRS_DEM)
    filas, cols = rasterio.transform.rowcol(transform, pts.geometry.x, pts.geometry.y)
    filas, cols = np.asarray(filas), np.asarray(cols)
    dentro = ((filas >= 0) & (filas < pendiente.shape[0])
              & (cols >= 0) & (cols < pendiente.shape[1]))
    valores = np.full(len(siniestros), np.nan, dtype="float32")
    valores[dentro] = pendiente[filas[dentro], cols[dentro]]
    siniestros["pendiente_pct"] = np.round(valores, 1)
    siniestros.to_file(CARPETA / "siniestros_preparados.gpkg", driver="GPKG")

    # 4. estadística zonal: pendiente y elevación media de cada barrio
    barrios = gpd.read_file(CARPETA / "barrios.gpkg")
    b9377 = barrios.to_crs(CRS_DEM)
    ids = rasterize(((geom, k + 1) for k, geom in enumerate(b9377.geometry)),
                    out_shape=pendiente.shape, transform=transform, fill=0, dtype="int32")
    for nombre, arreglo in [("pendiente_media_pct", pendiente), ("elevacion_media_m", dem)]:
        ok = (ids > 0) & ~np.isnan(arreglo)
        suma = np.bincount(ids[ok], weights=arreglo[ok], minlength=len(barrios) + 1)
        n = np.bincount(ids[ok], minlength=len(barrios) + 1)
        barrios[nombre] = np.round(suma[1:] / np.maximum(n[1:], 1), 1)
    barrios.to_file(CARPETA / "barrios.gpkg", driver="GPKG")

    # 5. mapa: pendiente (vista a 20 m para dibujar) y pendiente media por barrio
    naranjas = LinearSegmentedColormap.from_list(
        "naranjas", ["#fde3cc", "#fbc08e", "#f79a52", "#e8772a", "#c25a14", "#8f3f0c"])
    paso = 4
    vista = np.where(ids > 0, pendiente, np.nan)[::paso, ::paso]   # solo dentro de Medellín
    ext = [transform.c, transform.c + CELDA * pendiente.shape[1],
           transform.f - CELDA * pendiente.shape[0], transform.f]
    contorno = b9377.union_all()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 6), facecolor="white")
    fig.subplots_adjust(left=0.01, right=0.9, top=0.86, bottom=0.06, wspace=0.04)
    im = ax1.imshow(np.clip(vista, 0, 60), extent=ext, cmap=naranjas, interpolation="nearest")
    b9377.assign(p=barrios["pendiente_media_pct"]).plot(
        column="p", ax=ax2, cmap=naranjas, vmin=0, vmax=60, edgecolor="white", linewidth=0.3)
    for ax, titulo in [(ax1, "A. Pendiente del terreno (celdas de 5 m)"),
                       (ax2, "B. Pendiente media por barrio o vereda")]:
        gpd.GeoSeries([contorno], crs=CRS_DEM).boundary.plot(ax=ax, color="#5c5c5c", linewidth=0.8)
        ax.set_title(titulo, loc="left", fontsize=11.5, color="#1f1f1f")
        ax.set_axis_off()
    barra = fig.colorbar(im, cax=fig.add_axes([0.92, 0.2, 0.012, 0.55]), extend="max")
    barra.set_label("Pendiente (%)", color="#5c5c5c")
    barra.outline.set_visible(False)
    fig.suptitle("Pendiente del terreno en Medellín (DTM de 1 m, método de Horn)",
                 x=0.02, y=0.97, ha="left", fontsize=13.5, color="#1f1f1f")
    fig.text(0.02, 0.01, "Escala cortada en 60 %. Mosaico de 5 m (promedio del DTM de 1 m). EPSG:9377.",
             fontsize=8.5, color="#5c5c5c")
    figura = Path(__file__).resolve().parent / "figuras" / "mapa_pendiente.png"
    figura.parent.mkdir(exist_ok=True)
    fig.savefig(figura, dpi=160)

    # ---------------------------------------------------------- resumen ---
    p = siniestros.loc[siniestros["con_victimas"] == 1, "pendiente_pct"]     # base de análisis
    print(f"Mosaico: {dem.shape[1]} x {dem.shape[0]} celdas de {CELDA:.0f} m; "
          f"elevación {np.nanmin(dem):.0f} a {np.nanmax(dem):.0f} m")
    print(f"Siniestros con víctimas con pendiente: {p.notna().sum():,} de {len(p):,}")
    print(f"Pendiente en los siniestros: mediana {p.median():.1f} %, "
          f"p90 {p.quantile(0.9):.1f} %, máx {p.max():.1f} %")
    print("Siniestros por rango de pendiente:")
    rangos = np.digitize(p, [3, 8, 15]).astype(int)
    etiquetas = {0: "plano (< 3 %)", 1: "suave (3-8 %)", 2: "fuerte (8-15 %)", 3: "muy fuerte (> 15 %)"}
    for k, n in zip(*np.unique(rangos[p.notna()], return_counts=True)):
        print(f"    {etiquetas[k]:<20} {n:>7,} ({n / p.notna().sum():.1%})")
    print(f"Pendiente media por barrio: {barrios['pendiente_media_pct'].min():.1f} a "
          f"{barrios['pendiente_media_pct'].max():.1f} %")
