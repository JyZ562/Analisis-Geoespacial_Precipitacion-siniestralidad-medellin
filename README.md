# Influencia de la precipitación y la pendiente en la siniestralidad vial del Distrito de Medellín (2022–2024)

**Autor:** Jorge Andres Vivas Moreno — Ingeniero Civil e Ingeniero Sanitario · Especialización en Aprovechamiento de Recursos Hidráulicos  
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

- [`articulo_final/`](articulo_final/) — artículo final en Word (introducción, datos y metodología, resultados, discusión, conclusiones y referencias en APA).
- [`resultados/`](resultados/) — todas las figuras del trabajo en un solo lugar, numeradas en orden.
- [`codigo/`](codigo/) — scripts del análisis, uno por carpeta y en orden:
  - [`01_depuracion/`](codigo/01_depuracion/) — depuración de las bases de siniestros: registros sin coordenadas, con fecha no válida o duplicados, y marca de la base de análisis (siniestros con víctimas).
  - [`02_lluvia_y_pendiente/`](codigo/02_lluvia_y_pendiente/) — lluvia diaria SIATA, siniestros como puntos, lluvia del día interpolada con IDW, barrio catastral y pendiente del terreno (DTM de 1 m) en cada siniestro.
  - [`03_patrones_de_puntos/`](codigo/03_patrones_de_puntos/) — KDE de días secos y lluviosos, vecino más cercano, función L de Ripley y puntos críticos con DBSCAN.
  - [`04_regresion_logistica/`](codigo/04_regresion_logistica/) — regresión logística de la gravedad: ¿hay víctimas? (2022, choques) y ¿hay muertos? (2022–2024), con un modelo general y un modelo por tipo de terreno.
  - [`05_analisis_por_barrio/`](codigo/05_analisis_por_barrio/) — análisis por barrio: I de Moran, LISA, binomial negativa, OLS/SAR/SEM con AIC, regresión logística por barrio y GWR de la densidad de siniestros y del exceso con lluvia.
- [`datos/limites/`](datos/limites/) — límite de barrios y veredas catastrales de Medellín (GeoMedellín, shapefile en ZIP).
- [`datos/procesados/`](datos/procesados/) — capas generadas por los scripts (GeoPackage y CSV, EPSG:3116).
- [`presentacion/`](presentacion/) — presentación de la propuesta (PowerPoint).
- [`datos/estaciones_pluviometricas/`](datos/estaciones_pluviometricas/) — series diarias de precipitación de 81 estaciones SIATA (ZIP con CSV) e inventario de estaciones SIATA, IDEAM y EPM (Word).
- [`datos/siniestros/`](datos/siniestros/) — bases de siniestralidad vial y de mortalidad 2022–2024 de la Secretaría de Movilidad de Medellín (CSV y Excel).
  - [`datos/siniestros/depurados/`](datos/siniestros/depurados/) — las mismas bases después de la depuración, hecha en el paso 1 con [`01a_depuracion_coordenadas.py`](codigo/01_depuracion/01a_depuracion_coordenadas.py):
    - se quitan los registros sin coordenadas, con fecha no válida o duplicados (siniestralidad: 79.395 de 85.793; mortalidad: 795 de 836);
    - la columna `BASE_ANALISIS` marca la **base de análisis**: los 66.252 siniestros con víctimas;
    - los registros quitados, con su motivo, quedan en `registros_eliminados.csv`.

    Los detalles están en su [README](datos/siniestros/depurados/README.md).
