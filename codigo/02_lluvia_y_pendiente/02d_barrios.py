"""
Paso 2d - Capa de barrios y veredas, y barrio de cada siniestro.

Qué hace:
    1. Lee la capa "Límite Barrio Vereda Catastral" de GeoMedellín directamente
       del ZIP (349 polígonos: barrios urbanos y veredas de corregimientos).
       Viene en EPSG:9377 (Origen Nacional); se proyecta a EPSG:3116 como las
       demás capas del proyecto.
    2. Asigna a cada siniestro el barrio o vereda donde cae, con una unión
       espacial (spatial join). Se usa la geometría y no el código de barrio
       de la base de Movilidad, porque esos códigos no siempre coinciden con
       los de catastro (p. ej. "Inst_8", "511" en lugar de "0511").
    3. Los siniestros que caen justo por fuera del límite (sobre vías
       limítrofes con Bello, Envigado o Itagüí, a menos de 150 m) se asignan
       al barrio más cercano.
    4. Crea el límite de Medellín uniendo todos los polígonos (se usa para
       recortar los mapas).

Entradas:
    datos/limites/shp_limite_barrio_vereda_cata.zip
    datos/procesados/siniestros_lluvia.gpkg          (paso 2c)

Salidas (datos/procesados/):
    barrios.gpkg                 polígonos con código, nombre, comuna y tipo (urbano/rural)
    limite_medellin.gpkg         contorno del municipio
    siniestros_preparados.gpkg   siniestros + lluvia + barrio catastral

Uso:
    python codigo/02_lluvia_y_pendiente/02d_barrios.py
"""

from pathlib import Path

import geopandas as gpd

RAIZ = Path(__file__).resolve().parents[2]
ZIP_BARRIOS = RAIZ / "datos" / "limites" / "shp_limite_barrio_vereda_cata.zip"
CARPETA = RAIZ / "datos" / "procesados"

DIST_MAX_BORDE = 150   # m, tolerancia para siniestros sobre el límite municipal

if __name__ == "__main__":
    # 1. barrios y veredas
    barrios = gpd.read_file(f"zip://{ZIP_BARRIOS}").to_crs("EPSG:3116")
    barrios = barrios.rename(columns={
        "codigo": "cod_barrio_cat", "nombre_bar": "barrio_cat",
        "comuna": "cod_comuna_cat", "nombre_com": "comuna_cat", "indicador_": "tipo",
    })
    # las 4 "Áreas de Expansión" no traen indicador; se toman como rurales
    barrios["tipo"] = barrios["tipo"].fillna("R").map({"U": "urbano", "R": "rural"})
    barrios["area_km2"] = (barrios.area / 1e6).round(3)
    barrios = barrios[["cod_barrio_cat", "barrio_cat", "cod_comuna_cat", "comuna_cat",
                       "tipo", "area_km2", "geometry"]]

    # 2. unión espacial: barrio donde cae cada siniestro
    siniestros = gpd.read_file(CARPETA / "siniestros_lluvia.gpkg")
    unidos = gpd.sjoin(siniestros, barrios, how="left", predicate="within")
    unidos = unidos[~unidos.index.duplicated()]        # por si un punto cae en un borde compartido
    sin_barrio = unidos["cod_barrio_cat"].isna()

    # 3. los que quedaron por fuera: barrio más cercano (máx. 150 m)
    cercanos = gpd.sjoin_nearest(siniestros[sin_barrio.values], barrios, how="left",
                                 max_distance=DIST_MAX_BORDE, distance_col="dist_borde_m")
    cercanos = cercanos[~cercanos.index.duplicated()]
    columnas = ["cod_barrio_cat", "barrio_cat", "cod_comuna_cat", "comuna_cat", "tipo"]
    unidos.loc[sin_barrio, columnas] = cercanos[columnas].to_numpy()

    unidos = unidos.drop(columns="index_right")
    unidos = unidos[unidos["cod_barrio_cat"].notna()]

    # 4. límite municipal
    limite = gpd.GeoDataFrame({"municipio": ["Medellín"]},
                              geometry=[barrios.union_all()], crs=barrios.crs)

    barrios.to_file(CARPETA / "barrios.gpkg", driver="GPKG")
    limite.to_file(CARPETA / "limite_medellin.gpkg", driver="GPKG")
    unidos.to_file(CARPETA / "siniestros_preparados.gpkg", driver="GPKG")

    # ---------------------------------------------------------- resumen ---
    print(f"Polígonos: {len(barrios)} ({(barrios['tipo'] == 'urbano').sum()} urbanos, "
          f"{(barrios['tipo'] == 'rural').sum()} rurales)")
    print(f"Siniestros dentro de un barrio:        {(~sin_barrio).sum():,}")
    print(f"Asignados al barrio más cercano:       {len(cercanos):,} "
          f"(distancia máx. {cercanos['dist_borde_m'].max():.0f} m)")
    print(f"Siniestros en la capa final:           {len(unidos):,}")
    base = unidos[unidos["con_victimas"] == 1]
    print(f"Base de análisis (con víctimas):       {len(base):,}")
    print(f"  en zona urbana:                      {(base['tipo'] == 'urbano').mean():.1%}")
    conteo = base.groupby("cod_barrio_cat").size()
    print(f"Barrios/veredas sin siniestros con víctimas: {len(barrios) - len(conteo)}")
    print(f"Siniestros con víctimas por barrio: mediana {conteo.median():.0f}, máx {conteo.max():,} "
          f"({base.loc[base['cod_barrio_cat'] == conteo.idxmax(), 'barrio_cat'].iloc[0]})")
