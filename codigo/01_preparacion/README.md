# Paso 1 - Preparación de los datos

Temas del curso: datos espaciales, proyecciones (EPSG), GeoDataFrame, ráster e interpolación espacial (IDW).

**Antes de este paso** se corre la depuración, que está en `datos/siniestros/depurados/`: elimina los registros sin coordenadas y los duplicados, y marca la base de análisis. Los detalles están en el [README de esa carpeta](../../datos/siniestros/depurados/README.md).

**Base de análisis:** los **66.252 siniestros con víctimas** (heridos o muertos), 2022–2024. Los "solo daños" (13.143) solo están completos en 2022, así que se conservan en las capas únicamente para el modelo A del paso 3.

Los scripts se corren en orden desde la carpeta raíz del repositorio:

```bash
pip install -r codigo/requirements.txt
python datos/siniestros/depurados/depuracion_coordenadas.py
python codigo/01_preparacion/01a_lluvia_estaciones.py
python codigo/01_preparacion/01b_siniestros_geo.py
python codigo/01_preparacion/01c_lluvia_siniestros_idw.py
python codigo/01_preparacion/01d_barrios.py
python codigo/01_preparacion/01e_mapa_idw.py
python codigo/01_preparacion/01f_pendiente_siniestros.py   # usa el DEM de datos/dem/ o, si no está, los rásteres de 5 m
python codigo/01_preparacion/01g_tipo_terreno.py
```

| Script | Qué hace | Salida en `datos/procesados/` |
|---|---|---|
| `01a_lluvia_estaciones.py` | Lee las 81 series diarias del SIATA del ZIP y las coordenadas del Word, y las recorta a 2022–2024 | `lluvia_diaria_estaciones.csv`, `estaciones_siata.gpkg` |
| `01b_siniestros_geo.py` | Convierte los siniestros depurados en puntos (EPSG:3116) y crea `con_victimas` (base de análisis) y `grave` | `siniestros.gpkg` |
| `01c_lluvia_siniestros_idw.py` | Interpola con IDW la lluvia del día en el punto de cada siniestro (6 estaciones más cercanas, p = 2) y marca el día lluvioso (> 1 mm) | `siniestros_lluvia.gpkg` |
| `01d_barrios.py` | Proyecta la capa de barrios y veredas de GeoMedellín (349 polígonos) y le asigna a cada siniestro su barrio con una unión espacial | `barrios.gpkg`, `limite_medellin.gpkg`, `siniestros_preparados.gpkg` |
| `01e_mapa_idw.py` | Mapa de la superficie IDW recortada al límite de Medellín | `figuras/mapa_idw.png` (en esta carpeta) |
| `01f_pendiente_siniestros.py` | Une las 21 teselas del DTM de 1 m en un mosaico de 5 m, calcula la pendiente (%) con el método de Horn, la toma en cada siniestro y saca la pendiente y elevación media de cada barrio | `pendiente_5m.tif`, columnas nuevas en `siniestros_preparados.gpkg` y `barrios.gpkg`, `figuras/mapa_pendiente.png` |
| `01g_tipo_terreno.py` | Clasifica la pendiente en tipo de terreno INVÍAS: plano 0–5 %, ondulado 5–25 %, montañoso 25–75 % y escarpado > 75 % | columnas `terreno` y `terreno_barrio` |

## Resultados (base de análisis: 66.252 siniestros con víctimas)

- **Estaciones:** las 81 tienen más del 80 % de los días con dato en 2022–2024. Cada día hay entre 70 y 81 estaciones con dato.
- **Siniestros:** 79.395 puntos después de la depuración. De ellos, 66.252 tienen víctimas, todos dentro de Medellín; el 97,0 % está en zona urbana.
- **Lluvia (IDW):**
  - Mediana de la distancia a la estación más cercana: 911 m; máximo: 5,3 km.
  - El **49,8 %** de los siniestros con víctimas ocurrió en día lluvioso (> 1 mm).
- **Chequeo del IDW:** los agentes reportaron la vía "Húmeda" en el 25,7 % de los siniestros de días lluviosos y solo en el 2,9 % de los de días secos. La lluvia interpolada coincide con lo observado en campo.
- **Barrios:**
  - 151 puntos caían justo por fuera del límite, sobre vías limítrofes a 111 m como máximo, y se asignaron al barrio más cercano.
  - Mediana: 143 siniestros con víctimas por barrio. El máximo, 1.079, está en La Candelaria. Solo 13 de 349 polígonos no tienen siniestros con víctimas.
  - Se usa la geometría y no el código de barrio de la base de Movilidad, porque esos códigos coinciden con los de catastro solo en el 72 % de los casos (aparecen formatos como `Inst_8` o `511` en lugar de `0511`).
- **Pendiente** (DTM de terreno, sin edificios, EPSG:9377, elevación de 1.144 a 3.141 m):
  - En los siniestros con víctimas, la mediana es de 5,4 % y el p90 de 22,2 %.
  - Por rangos: 31,3 % plano (< 3 %), 31,8 % suave (3–8 %), 18,1 % fuerte (8–15 %) y 18,8 % muy fuerte (> 15 %).
  - La pendiente media por barrio va de 1,7 % a 76,2 %.
- **Tipo de terreno (INVÍAS), siniestros con víctimas:**

  | Terreno | Siniestros | % | Muertos | % con muertos, día seco | % con muertos, día lluvioso |
  |---|---|---|---|---|---|
  | Plano (0–5 %) | 31.892 | 48,1 | 234 | 0,74 | 0,73 |
  | Ondulado (5–25 %) | 29.091 | 43,9 | 213 | 0,76 | 0,70 |
  | Montañoso (25–75 %) | 5.203 | 7,9 | 35 | 0,54 | 0,81 |
  | Escarpado (> 75 %) | 66 | 0,1 | 1 | 0,00 | 3,03 |

  En terreno montañoso, el % de siniestros con muertos sube de 0,54 % en días secos a 0,81 % en días lluviosos. En el paso 3 se prueba con controles. Como el escarpado solo tiene 66 siniestros, en los modelos se une con el montañoso.

  Por pendiente media, los barrios y veredas quedan así: 33 planos (todos urbanos), 159 ondulados, 156 montañosos y 1 escarpado.

![Mapa IDW](figuras/mapa_idw.png)

![Mapa de pendiente](figuras/mapa_pendiente.png)

## Limitaciones a tener en cuenta

- **La lluvia es el total del día,** no la lluvia a la hora exacta del siniestro.
- **El DTM (1,7 GB) no está en GitHub.** Va en `datos/dem/` en el computador, carpeta incluida en `.gitignore`. Los resultados (`pendiente_5m.tif` y `dem_5m.tif`) sí están en el repositorio. **Si el DTM no está, `01f` usa esos dos archivos**, así que todo el flujo corre igual desde una copia nueva del repositorio.
- **La pendiente de 5 m es la del terreno alrededor del punto.** Cerca de taludes, muros, puentes o viaductos puede no ser la pendiente de la vía.
- **El inventario incluye estaciones lejanas,** como Samaná y Guatapé. No influyen porque el IDW solo usa las 6 estaciones más cercanas.
