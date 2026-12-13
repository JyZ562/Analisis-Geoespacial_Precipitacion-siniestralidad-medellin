# Paso 1 - Preparación de los datos

Temas del curso: datos espaciales, proyecciones (EPSG), GeoDataFrame, ráster, interpolación espacial (IDW).

Los scripts se corren en orden desde la carpeta raíz del repositorio:

```bash
pip install -r codigo/requirements.txt
python codigo/01_preparacion/01a_lluvia_estaciones.py
python codigo/01_preparacion/01b_siniestros_geo.py
python codigo/01_preparacion/01c_lluvia_siniestros_idw.py
python codigo/01_preparacion/01d_barrios.py
python codigo/01_preparacion/01e_mapa_idw.py
python codigo/01_preparacion/01f_pendiente_siniestros.py   # necesita el DEM en datos/dem/
python codigo/01_preparacion/01g_tipo_terreno.py
```

| Script | Qué hace | Salida en `datos/procesados/` |
|---|---|---|
| `01a_lluvia_estaciones.py` | Lee las 81 series diarias SIATA del ZIP y las coordenadas del Word, y las recorta a 2022–2024 | `lluvia_diaria_estaciones.csv`, `estaciones_siata.gpkg` |
| `01b_siniestros_geo.py` | Convierte los siniestros depurados en puntos (EPSG:3116) y crea `grave` = 1 si hubo heridos o muertos | `siniestros.gpkg` |
| `01c_lluvia_siniestros_idw.py` | Interpola con IDW (6 estaciones más cercanas, p = 2) la lluvia del día en el punto de cada siniestro y marca el día lluvioso (> 1 mm) | `siniestros_lluvia.gpkg` |
| `01d_barrios.py` | Proyecta la capa de barrios y veredas de GeoMedellín (349 polígonos) y le asigna a cada siniestro su barrio con una unión espacial | `barrios.gpkg`, `limite_medellin.gpkg`, `siniestros_preparados.gpkg` |
| `01e_mapa_idw.py` | Mapa de la superficie IDW recortada al límite de Medellín: lluvia media diaria 2022–2024 y el día más lluvioso (16/09/2022) con sus siniestros | `figuras/mapa_idw.png` (en esta carpeta) |
| `01f_pendiente_siniestros.py` | Une las 21 teselas del DTM de 1 m en un mosaico de 5 m, calcula la pendiente (%) con el método de Horn, la toma en cada siniestro y calcula la pendiente y elevación media de cada barrio | `pendiente_5m.tif`; agrega `pendiente_pct` a `siniestros_preparados.gpkg` y `pendiente_media_pct`, `elevacion_media_m` a `barrios.gpkg`; `figuras/mapa_pendiente.png` |
| `01g_tipo_terreno.py` | Clasifica la pendiente según el tipo de terreno del INVÍAS: Plano 0–5 %, Ondulado 5–25 %, Montañoso 25–75 % y Escarpado > 75 % | agrega `terreno` a `siniestros_preparados.gpkg` y `terreno_barrio` a `barrios.gpkg` |

## Resultados

- **Estaciones:** las 81 estaciones tienen más del 80 % de los días con dato en 2022–2024. Cada día hay entre 70 y 81 estaciones con dato.
- **Siniestros:** 79.467 puntos, todos dentro de Medellín. El 83,5 % tuvo heridos o muertos.
- **Distancia a la estación más cercana:** mediana de 908 m y máximo de 5,3 km.
- **Días lluviosos:** el 52,1 % de los siniestros ocurrió en un día con más de 1 mm de lluvia.
- **Chequeo del IDW:** los agentes reportan la vía "Húmeda" en el 24,7 % de los siniestros de días lluviosos y en el 2,7 % de los de días secos. La lluvia interpolada coincide con lo observado en campo.
- **Barrios:** los 79.467 siniestros quedaron asignados a un barrio o vereda catastral. 152 caían justo por fuera del límite, sobre vías limítrofes con municipios vecinos, a 111 m como máximo, y se asignaron al barrio más cercano. El 97,1 % está en zona urbana. Solo 12 de los 349 polígonos no tienen siniestros. La mediana es de 173 siniestros por barrio y el máximo, 1.382, está en Perpetuo Socorro.
- **Por qué se usa la geometría y no el código de barrio de la base de Movilidad:** esos códigos coinciden con los de catastro solo en el 72 % de los casos, porque usan formatos como `Inst_8` o `511` en lugar de `0511`.
- **Pendiente:** el DTM es de terreno (sin edificios), en EPSG:9377 y con elevaciones de 1.144 a 3.141 m. Todos los siniestros tienen valor de pendiente, con mediana de 5,1 % y p90 de 21,3 %. Por rangos: el 32,6 % es plano (< 3 %), el 32,0 % suave (3–8 %), el 17,5 % fuerte (8–15 %) y el 17,8 % muy fuerte (> 15 %). La pendiente media por barrio va de 1,7 % a 76,2 %.
- **Tipo de terreno (INVÍAS):**

  | Terreno | Siniestros | % | % graves, día seco* | % graves, día lluvioso* | Muertos |
  |---|---|---|---|---|---|
  | Plano (0–5 %) | 39.556 | 49,8 | 85,1 | 76,8 | 234 |
  | Ondulado (5–25 %) | 33.944 | 42,7 | 89,4 | 82,3 | 213 |
  | Montañoso (25–75 %) | 5.892 | 7,4 | 91,6 | 85,5 | 35 |
  | Escarpado (> 75 %) | 75 | 0,1 | 86,8 | 89,2 | 1 |

  \* Mezcla años con distinto registro de "solo daños": ver la corrección más abajo y el paso 3.

  Por pendiente media, los barrios y veredas quedan así: 33 planos (todos urbanos), 159 ondulados, 156 montañosos y 1 escarpado. Como el terreno escarpado solo tiene 75 siniestros, en los modelos conviene unirlo con el montañoso ("Montañoso o escarpado", > 25 %).
- **⚠️ Corrección (descubierta en el paso 3):** los siniestros de **"solo daños" solo están completos en 2022** (13.066; en 2023 hay 85 y en 2024 ninguno: desde 2023 la base solo trae siniestros con víctimas). Además, 2022 fue mucho más lluvioso (≈ 60 % de días con lluvia, contra 40–44 % en 2023 y 2024). Por eso **los "% graves" de esta carpeta mezclan años y no deben interpretarse** como efecto de la lluvia o del terreno. Por ejemplo, la idea inicial de que con lluvia "sube la proporción de solo daños" salía sobre todo de que 2022 fue lluvioso *y* es el único año con solo daños. El análisis correcto, separando los datos donde la comparación es válida, está en el paso 3.

![Mapa IDW](figuras/mapa_idw.png)

![Mapa de pendiente](figuras/mapa_pendiente.png)

## Limitaciones a tener en cuenta

- La lluvia es el **total del día**, así que no indica si llovía a la hora exacta del siniestro.
- **El DTM (1,7 GB) no está en GitHub.** Va en `datos/dem/` en el computador, carpeta incluida en `.gitignore`. El resultado (`pendiente_5m.tif`) sí está en el repositorio.
- **La pendiente de 5 m es la del terreno alrededor del punto.** Cerca de taludes o muros puede salir más alta que la de la vía misma; por eso se usan rangos y no solo el valor exacto.
- El inventario incluye estaciones lejanas, como Samaná y Guatapé. No influyen porque el IDW solo usa las 6 estaciones más cercanas, y para un siniestro en Medellín esas siempre están dentro del valle.
