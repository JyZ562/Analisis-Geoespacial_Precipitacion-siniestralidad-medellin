# Influencia de la precipitación y la pendiente en la siniestralidad vial del Distrito de Medellín (2022–2024)

**Autor:** Jorge Andres Vivas Moreno — Ingeniero Civil e Ingeniero Sanitario · Especialización en Recursos Hídricos  
**Curso:** Análisis Geoespacial · Prof. Edier Vicente Aristizábal Giraldo · Semestre 2026-02  
Departamento de Geociencias y Medio Ambiente · Facultad de Minas · Universidad Nacional de Colombia, Sede Medellín

## Pregunta de investigación

¿La precipitación y la pendiente del terreno aumentan la ocurrencia y la gravedad de los siniestros viales en Medellín, y en qué zonas de la ciudad es mayor ese efecto?

## Datos

| Tipo | Capa | Fuente |
|---|---|---|
| Punto (0D) | Siniestros viales 2022–2024 (IPAT) | Secretaría de Movilidad de Medellín |
| Punto (0D) | Estaciones pluviométricas (precipitación diaria) | SIATA / IDEAM |
| Área (2D) | Comunas y barrios | GeoMedellín |
| Superficie (3D) | Raster de pendientes del terreno (%) | — |

Cada siniestro toma el valor de pendiente de la celda donde ocurrió, junto con la lluvia del día.

## Contenido

- [`codigo/`](codigo/) — scripts del análisis, uno por carpeta y en orden:
  - [`01_preparacion/`](codigo/01_preparacion/) — lluvia diaria SIATA, siniestros como puntos, lluvia del día interpolada con IDW, barrio catastral y pendiente del terreno (DTM de 1 m) en cada siniestro.
  - [`02_patrones_puntos/`](codigo/02_patrones_puntos/) — KDE de días secos y lluviosos, vecino más cercano, función L de Ripley y puntos críticos con DBSCAN.
  - [`03_regresion_logistica/`](codigo/03_regresion_logistica/) — regresión logística de la gravedad: ¿hay víctimas? (2022, choques) y ¿hay muertos? (2022–2024), con un modelo general y un modelo por tipo de terreno.
  - [`04_analisis_barrios/`](codigo/04_analisis_barrios/) — análisis por barrio: I de Moran, LISA, binomial negativa, OLS/SAR/SEM con AIC, regresión logística por barrio y GWR de la densidad de siniestros y del exceso con lluvia.
- [`datos/limites/`](datos/limites/) — límite de barrios y veredas catastrales de Medellín (GeoMedellín, shapefile en ZIP).
- [`datos/procesados/`](datos/procesados/) — capas generadas por los scripts (GeoPackage y CSV, EPSG:3116).
- [`presentacion/`](presentacion/) — presentación de la propuesta (PowerPoint).
- [`datos/estaciones_pluviometricas/`](datos/estaciones_pluviometricas/) — series diarias de precipitación de 81 estaciones SIATA (ZIP con CSV) e inventario de estaciones SIATA, IDEAM y EPM (Word).
- [`datos/siniestros/`](datos/siniestros/) — bases de siniestralidad vial y de mortalidad 2022–2024 de la Secretaría de Movilidad de Medellín (CSV y Excel).
  - [`datos/siniestros/depurados/`](datos/siniestros/depurados/) — las mismas bases después de la depuración, hecha con el script [`depuracion_coordenadas.py`](datos/siniestros/depurados/depuracion_coordenadas.py):
    - se quitan los registros sin coordenadas, con fecha no válida o duplicados (siniestralidad: 79.395 de 85.793; mortalidad: 795 de 836);
    - la columna `BASE_ANALISIS` marca la **base de análisis**: los 66.252 siniestros con víctimas;
    - los registros quitados, con su motivo, quedan en `registros_eliminados.csv`.

    Los detalles están en su [README](datos/siniestros/depurados/README.md).
